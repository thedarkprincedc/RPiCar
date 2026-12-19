(() => {
    const badge = document.getElementById("control-ws-badge");
    const driveModeSelect = document.getElementById("drive-mode");
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const wsUrl = `${protocol}//${window.location.host}/ws/control`;

    let ws = null;
    let activeCommand = null;
    let keepaliveTimer = null;
    const keys = new Set();

    function setBadge(connected) {
        if (!badge) return;
        badge.textContent = connected ? "Controls: Online" : "Controls: Offline";
        badge.className = `badge ${connected ? "bg-success" : "bg-secondary"}`;
    }

    function sendPayload(payload) {
        if (!ws || ws.readyState !== WebSocket.OPEN) {
            return;
        }
        ws.send(JSON.stringify(payload));
    }

    function sendStop() {
        activeCommand = null;
        stopKeepalive();
        sendPayload({ type: "control", command: "stop" });
    }

    function startKeepalive(getPayload) {
        stopKeepalive();
        keepaliveTimer = window.setInterval(() => {
            const payload = getPayload();
            if (payload) {
                sendPayload(payload);
            } else {
                stopKeepalive();
            }
        }, 150);
    }

    function stopKeepalive() {
        if (keepaliveTimer !== null) {
            window.clearInterval(keepaliveTimer);
            keepaliveTimer = null;
        }
    }

    function connect() {
        ws = new WebSocket(wsUrl);

        ws.onopen = () => {
            console.log("Control WebSocket connected");
            setBadge(true);
        };

        ws.onclose = () => {
            console.log("Control WebSocket disconnected");
            setBadge(false);
            stopKeepalive();
            window.setTimeout(connect, 1500);
        };

        ws.onerror = (error) => {
            console.error("Control WebSocket error:", error);
        };
    }

    // Hold-to-drive buttons
    document.querySelectorAll("[data-command]").forEach((btn) => {
        const command = btn.dataset.command;
        if (command === "stop") {
            btn.addEventListener("click", () => {
                keys.clear();
                sendStop();
            });
            return;
        }

        const startCmd = (event) => {
            event.preventDefault();
            activeCommand = command;
            const payload = { type: "control", command };
            sendPayload(payload);
            startKeepalive(() => (activeCommand ? { type: "control", command: activeCommand } : null));
        };

        const endCmd = () => {
            if (activeCommand === command) {
                sendStop();
            }
        };

        btn.addEventListener("pointerdown", startCmd);
        btn.addEventListener("pointerup", endCmd);
        btn.addEventListener("pointerleave", endCmd);
        btn.addEventListener("pointercancel", endCmd);
    });

    // Keyboard WASD / Arrow controls
    const KEY_MAP = {
        w: "up",
        arrowup: "up",
        s: "down",
        arrowdown: "down",
        a: "left",
        arrowleft: "left",
        d: "right",
        arrowright: "right",
    };

    function computeKeyPayload() {
        let x = 0.0;
        let y = 0.0;
        if (keys.has("up")) y += 1.0;
        if (keys.has("down")) y -= 1.0;
        if (keys.has("left")) x -= 1.0;
        if (keys.has("right")) x += 1.0;
        if (x === 0.0 && y === 0.0) {
            return null;
        }
        return { type: "control", x, y };
    }

    function sendKeys() {
        const payload = computeKeyPayload();
        if (!payload) {
            sendStop();
            return;
        }
        sendPayload(payload);
        startKeepalive(computeKeyPayload);
    }

    window.addEventListener("keydown", (event) => {
        if (event.target && ["INPUT", "SELECT", "TEXTAREA"].includes(event.target.tagName)) {
            return;
        }
        const dir = KEY_MAP[event.key.toLowerCase()];
        if (!dir) return;
        event.preventDefault();
        if (!keys.has(dir)) {
            keys.add(dir);
            sendKeys();
        }
    });

    window.addEventListener("keyup", (event) => {
        const dir = KEY_MAP[event.key.toLowerCase()];
        if (!dir) return;
        event.preventDefault();
        if (keys.delete(dir)) {
            sendKeys();
        }
    });

    window.addEventListener("blur", () => {
        keys.clear();
        sendStop();
    });

    // Drive mode switching
    if (driveModeSelect) {
        driveModeSelect.addEventListener("change", async () => {
            try {
                await fetch("/api/drive-mode", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ mode: driveModeSelect.value }),
                });
            } catch (err) {
                console.error("Failed to switch drive mode:", err);
            }
        });
    }

    connect();
})();
