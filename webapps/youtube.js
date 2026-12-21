// Saute les pubs vidéo de YouTube : dès qu'une pub démarre, elle est coupée,
// avancée jusqu'à sa fin, et le bouton « Ignorer » est cliqué s'il apparaît.
// Tous les lecteurs sont surveillés (la page d'accueil en cache un pour les aperçus).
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
                video.muted = false;            // la vidéo reprend avec le son
                delete video.dataset.riceMuted;
            }
        }
    }, 250);
})();
