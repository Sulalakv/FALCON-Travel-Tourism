// ==========================================================================
// FALCON TRAVEL - MAIN APPLICATION JAVASCRIPT
// ==========================================================================

document.addEventListener('DOMContentLoaded', function() {
    // ----------------------------------------------------------------------
    // 1. Hero Video Cycling (Sheet 1)
    // ----------------------------------------------------------------------
    var video1 = document.getElementById('video1');
    var video2 = document.getElementById('video2');
    var video3 = document.getElementById('video3');

    if (video1 && video2 && video3) {
        video1.onended = function() {
            video2.play().catch(function(e){});
            video1.style.opacity = 0;
            video2.style.opacity = 1;
        };

        video2.onended = function() {
            video3.play().catch(function(e){});
            video2.style.opacity = 0;
            video3.style.opacity = 1;
        };

        video3.onended = function() {
            video1.play().catch(function(e){});
            video3.style.opacity = 0;
            video1.style.opacity = 1;
        };
    }

// ----------------------------------------------------------------------
// 2. Featured Packages Slider (Sheet 3 - TinySlider)
// ----------------------------------------------------------------------
var sliderContainer = document.querySelector(".my-slider");

if (sliderContainer && typeof tns === 'function') {
    try {
        var slider = tns({
            container: ".my-slider",

            items: 1,
            slideBy: 1,
            speed: 600,

            autoplay: true,
            autoplayTimeout: 4000,
            autoplayHoverPause: true,
            autoplayButtonOutput: false,

            controls: true,
            controlsText: ["←", "→"],
            controlsPosition: "bottom",

            nav: true,
            navPosition: "bottom",

            mouseDrag: true,
            touch: true,

            loop: true,

            gutter: 15,

            responsive: {
                0: {
                    items: 1,
                    gutter: 10
                },
                576: {
                    items: 2,
                    gutter: 15
                },
                768: {
                    items: 3,
                    gutter: 15
                },
                992: {
                    items: 4,
                    gutter: 18
                },
                1200: {
                    items: 5,
                    gutter: 20
                }
            }
        });

    } catch (err) {
        console.warn("TinySlider init:", err);
    }
}


// ----------------------------------------------------------------------
// 3. Popular Destinations Cascading Auto-Slider (Sheet 4)
// ----------------------------------------------------------------------
(function initDestinationDeck() {
    const container = document.querySelector(".s4__swiper");
    if (!container) return;

    const slides = Array.from(container.querySelectorAll(".s4__article"));
    const total = slides.length;
    if (total === 0) return;

    let currentIndex = 0;
    let timer = null;
    const INTERVAL_MS = 3500; // Change destination every 3.5 seconds

    function renderDeck() {
        slides.forEach((slide, idx) => {
            slide.classList.remove("is-front", "is-second", "is-third");

            const offset = (idx - currentIndex + total) % total;
            if (offset === 0) {
                slide.classList.add("is-front");
            } else if (offset === 1) {
                slide.classList.add("is-second");
            } else if (offset === 2) {
                slide.classList.add("is-third");
            }
        });
    }

    function nextSlide() {
        currentIndex = (currentIndex + 1) % total;
        renderDeck();
    }

    function startAutoPlay() {
        stopAutoPlay();
        if (total > 1) {
            timer = setInterval(nextSlide, INTERVAL_MS);
        }
    }

    function stopAutoPlay() {
        if (timer) {
            clearInterval(timer);
            timer = null;
        }
    }

    // Clicking a background card advances directly to it
    slides.forEach((slide, idx) => {
        slide.addEventListener("click", () => {
            if (idx !== currentIndex) {
                currentIndex = idx;
                renderDeck();
                startAutoPlay();
            }
        });
    });

    // Pause rotation while hovering over the deck
    container.addEventListener("mouseenter", stopAutoPlay);
    container.addEventListener("mouseleave", startAutoPlay);

    // Initial render & start timer
    renderDeck();
    startAutoPlay();
})();

    // ----------------------------------------------------------------------
    // 4. Input Focus Effects
    // ----------------------------------------------------------------------
    var inputs = document.querySelectorAll(".input");
    inputs.forEach(function(input) {
        input.addEventListener("focus", function() {
            if (this.parentNode) {
                this.parentNode.classList.add("focus");
            }
        });
        input.addEventListener("blur", function() {
            if (this.parentNode && this.value === "") {
                this.parentNode.classList.remove("focus");
            }
        });
    });
});