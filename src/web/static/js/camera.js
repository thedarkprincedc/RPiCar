(() => {
    const video = document.getElementById("video");
    const placeholder = document.getElementById("video-placeholder");
    const statusText = document.getElementById("video-status");
    const spinner = document.getElementById("video-spinner");
    const hudFps = document.getElementById("hud-fps");

    function startFpsCounter() {
        if (!hudFps || typeof video.requestVideoFrameCallback !== "function") return;
        let frames = 0;
        let lastTime = performance.now();
        const tick = (now) => {
            frames += 1;
            const dt = now - lastTime;
            if (dt >= 500) {
                hudFps.textContent = ((frames * 1000) / dt).toFixed(1);
                frames = 0;
                lastTime = now;
            }
            video.requestVideoFrameCallback(tick);
        };
        video.requestVideoFrameCallback(tick);
    }

    function showPlaceholder(message, isError = false) {
        statusText.textContent = message;
        if (spinner) {
            spinner.classList.toggle("d-none", isError);
        }
        placeholder.classList.remove("d-none");
        video.classList.add("d-none");
    }

    video.addEventListener("loadedmetadata", () => {
        placeholder.classList.add("d-none");
        video.classList.remove("d-none");
        startFpsCounter();
    });

    async function start() {
        const pc = new RTCPeerConnection({ iceServers: [] });

        pc.ontrack = (event) => {
            video.srcObject = event.streams[0];
        };

        pc.onconnectionstatechange = () => {
            console.log("WebRTC connection:", pc.connectionState);
            if (pc.connectionState === "failed" || pc.connectionState === "disconnected") {
                showPlaceholder("Camera stream disconnected", true);
            }
        };

        pc.addTransceiver("video", { direction: "recvonly" });

        try {
            const offer = await pc.createOffer();
            await pc.setLocalDescription(offer);

            const response = await fetch("/offer", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    sdp: pc.localDescription.sdp,
                    type: pc.localDescription.type,
                }),
            });

            if (!response.ok) {
                const body = await response.json().catch(() => ({}));
                showPlaceholder(body.error || "Camera unavailable", true);
                pc.close();
                return;
            }

            const answer = await response.json();
            await pc.setRemoteDescription(answer);
        } catch (err) {
            console.error("Failed to start WebRTC camera:", err);
            showPlaceholder("Camera unavailable", true);
            pc.close();
        }
    }

    start();
})();
