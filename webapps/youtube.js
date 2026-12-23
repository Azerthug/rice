// Skips YouTube video ads: as soon as an ad starts, it is muted, fast-forwarded
// to its end, and the "Skip" button is clicked if it appears.
// Every player is watched (the home page hides one for previews).
(() => {
    setInterval(() => {
        for (const player of document.querySelectorAll(".html5-video-player")) {
            const video = player.querySelector("video");
            if (!video) continue;
            if (player.classList.contains("ad-showing")) {
                if (!video.muted) { video.muted = true; video.dataset.riceMuted = "1"; }
                if (Number.isFinite(video.duration) && video.duration > 0) video.currentTime = video.duration;
                player.querySelectorAll(".ytp-skip-ad-button, .ytp-ad-skip-button, .ytp-ad-skip-button-modern")
                    .forEach((b) => b.click());
            } else if (video.dataset.riceMuted) {
                video.muted = false;            // the video resumes with sound
                delete video.dataset.riceMuted;
            }
        }
    }, 250);
})();
