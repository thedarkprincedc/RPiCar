(() => {
    const badge = document.getElementById("telemetry-ws-badge");
    const elBattery = document.getElementById("tel-battery");
    const elSpeed = document.getElementById("tel-speed");
    const elMotors = document.getElementById("tel-motors");
    const elCpu = document.getElementById("tel-cpu");
    const elSource = document.getElementById("tel-source");
    const elController = document.getElementById("tel-controller");
    const driveModeSelect = document.getElementById("drive-mode");
    const hudSpeed = document.getElementById("hud-speed");
    const hudBattery = document.getElementById("hud-battery");
    const hudSource = document.getElementById("hud-source");
    const hudMode = document.getElementById("hud-mode");

    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const wsUrl = `${protocol}//${window.location.host}/ws/telemetry`;

    function setBadge(connected) {
        if (!badge) return;
        badge.textContent = connected ? "Telemetry: Online" : "Telemetry: Offline";
        badge.className = `badge ${connected ? "bg-success" : "bg-secondary"}`;
    }

    function render(data) {
        const batteryText =
            data.battery_voltage != null && data.battery_percent != null
                ? `${data.battery_voltage.toFixed(1)}V (${data.battery_percent.toFixed(0)}%)`
                : data.battery_voltage != null
                  ? `${data.battery_voltage.toFixed(1)}V`
                  : "--";
        const speedText = `${(data.speed_percent ?? 0).toFixed(0)}%`;
        const sourceText = data.active_source || "none";

        if (elBattery) elBattery.textContent = batteryText;
        if (hudBattery) hudBattery.textContent = batteryText;
        if (elSpeed) elSpeed.textContent = speedText;
        if (hudSpeed) hudSpeed.textContent = speedText;
        if (elMotors) {
            const left = (data.left_motor ?? 0).toFixed(2);
            const right = (data.right_motor ?? 0).toFixed(2);
            elMotors.textContent = `${left} / ${right}`;
        }
        if (elCpu) {
            elCpu.textContent = data.cpu_temperature != null ? `${data.cpu_temperature.toFixed(1)}°C` : "--";
        }
        if (elSource) elSource.textContent = sourceText;
        if (hudSource) hudSource.textContent = sourceText;
        if (hudMode && data.drive_mode) hudMode.textContent = data.drive_mode;
        if (elController) {
            elController.textContent = data.controller_connected
                ? (data.controller_type || "Connected")
                : "None";
        }
        if (driveModeSelect && data.drive_mode && document.activeElement !== driveModeSelect) {
            driveModeSelect.value = data.drive_mode;
        }
    }

    function connect() {
        const ws = new WebSocket(wsUrl);

        ws.onopen = () => {
            console.log("Telemetry WebSocket connected");
            setBadge(true);
        };

        ws.onclose = () => {
            console.log("Telemetry WebSocket disconnected");
            setBadge(false);
            window.setTimeout(connect, 1500);
        };

        ws.onerror = (error) => {
            console.error("Telemetry WebSocket error:", error);
        };

        ws.onmessage = (event) => {
            try {
                const telemetry = JSON.parse(event.data);
                render(telemetry);
            } catch (err) {
                console.error("Failed to parse telemetry payload:", err);
            }
        };
    }

    connect();
})();
