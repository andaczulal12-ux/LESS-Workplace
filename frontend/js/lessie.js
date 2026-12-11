const LESSIE_ASSET = new URL(
    "../assets/lessie/lessie.svg",
    import.meta.url
).href;

const ALLOWED_TARGETS = new Set([
    "nav-dashboard",
    "nav-people",
    "nav-organization",
    "nav-messages",
    "nav-inbox",
    "nav-time",
    "nav-earnings",
    "nav-documents",
    "nav-profile",
    "nav-assistant",
    "nav-hr",
    "nav-admin",
    "header-search",
    "header-notifications",
    "header-profile",
    "guide-clock-in",
    "guide-clock-out",
    "guide-start-break",
    "guide-end-break",
    "current-password",
    "profile-name",
    "guide-profile-photo",
    "guide-dark-mode",
    "guide-light-mode",
    "guide-logout",
    "guide-new-chat",
    "guide-send-message",
    "guide-attach-file",
    "guide-upload-document"
]);

let activeFlight = null;
let pendingTarget = null;

function wait(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

export function initializeLessie() {
    const launcher = document.getElementById("lessie-launcher");
    const icon = launcher?.querySelector(".lessie-icon");

    if (!icon) return;

    const fairy = document.createElement("img");

    fairy.src = LESSIE_ASSET;
    fairy.alt = "";
    fairy.draggable = false;

    icon.replaceChildren(fairy);

    launcher.setAttribute("aria-label", "Ask Lessie AI");
    launcher.title = "Ask Lessie";
}

function isVisible(element) {
    return Boolean(
        element &&
        element.isConnected &&
        element.getClientRects().length &&
        !element.closest("[hidden]") &&
        getComputedStyle(element).visibility !== "hidden"
    );
}

function clamp(value, min, max) {
    return Math.max(min, Math.min(max, value));
}

function getPosition(element, width, height) {
    const rect = element.getBoundingClientRect();

    return {
        x: clamp(
            rect.left + rect.width / 2 - width / 2,
            0,
            window.innerWidth - width
        ),
        y: clamp(
            rect.top + rect.height / 2 - height / 2,
            0,
            window.innerHeight - height
        )
    };
}

function getDestination(target, width, height) {
    const rect = target.getBoundingClientRect();

    let x = rect.right + 8;
    let y = rect.top + rect.height / 2 - height / 2;

    if (x + width > window.innerWidth) {
        x = rect.left - width - 8;
    }

    if (x < 0) {
        x = rect.left + rect.width / 2 - width / 2;
        y = rect.bottom + 8;
    }

    return {
        x: clamp(x, 0, window.innerWidth - width),
        y: clamp(y, 0, window.innerHeight - height)
    };
}

function createFlyingFairy() {
    const fairy = document.createElement("div");

    fairy.className = "lessie-flying";
    fairy.setAttribute("aria-hidden", "true");

    const image = document.createElement("img");

    image.src = new URL(
        "../assets/lessie/lessie-flying.svg",
        import.meta.url
    ).href;
    image.alt = "";
    image.draggable = false;

    fairy.append(image);
    document.body.append(fairy);

    return fairy;
}

function transform(position, rotation = 0, flip = 1) {
    return `translate(${position.x}px, ${position.y}px)
            rotate(${rotation}deg)
            scaleX(${flip})`;
}

async function animateFlight(
    fairy,
    start,
    destination,
    duration
) {
    const middle = {
        x: clamp(
            (start.x + destination.x) / 2 + 35,
            0,
            window.innerWidth - fairy.offsetWidth
        ),
        y: clamp(
            (start.y + destination.y) / 2 - 25,
            0,
            window.innerHeight - fairy.offsetHeight
        )
    };

    const animation = fairy.animate([
        { transform: transform(start) },
        { transform: transform(middle, 8) },
        { transform: transform(destination) }
    ], {
        duration,
        easing: "ease-in-out",
        fill: "forwards"
    });

    try {
        await animation.finished;
        fairy.style.transform = transform(destination);
    } finally {
        animation.cancel();
    }
}

async function performFlight(targetId) {
    if (!ALLOWED_TARGETS.has(targetId)) {
        return false;
    }

    const launcher = document.getElementById("lessie-launcher");
    const target = document.getElementById(targetId);

    if (!isVisible(launcher) || !isVisible(target)) {
        return false;
    }

    let fairy = null;

    try {
        const reducedMotion = window.matchMedia(
            "(prefers-reduced-motion: reduce)"
        ).matches;

        target.scrollIntoView({
            behavior: reducedMotion ? "instant" : "smooth",
            block: "nearest",
            inline: "nearest"
        });

        await wait(reducedMotion ? 0 : 350);

        if (!isVisible(target)) return false;

        if (reducedMotion) {
            target.classList.add("lessie-target");
            await wait(2000);
            return true;
        }

        fairy = createFlyingFairy();

        const width = fairy.offsetWidth;
        const height = fairy.offsetHeight;

        const start = getPosition(
            launcher,
            width,
            height
        );

        const destination = getDestination(
            target,
            width,
            height
        );

        fairy.style.transform = transform(start);
        launcher.classList.add("lessie-away");

        await animateFlight(
            fairy,
            start,
            destination,
            1000
        );

        if (!isVisible(target)) return false;

        const flip = destination.x >
            target.getBoundingClientRect().right ? -1 : 1;

        fairy.style.transform = transform(
            destination, 0, flip
        );

        target.classList.add("lessie-target");

        await wait(2200);

        target.classList.remove("lessie-target");

        if (isVisible(launcher)) {
            const returnPosition = getPosition(
                launcher,
                width,
                height
            );

            await animateFlight(
                fairy,
                destination,
                returnPosition,
                800
            );
        }

        return true;

    } finally {
        fairy?.remove();
        launcher.classList.remove("lessie-away");
        target.classList.remove("lessie-target");
    }
}

export async function flyLessieTo(targetId) {
    if (!ALLOWED_TARGETS.has(targetId)) {
        return false;
    }

    if (activeFlight) {
        pendingTarget = targetId;
        return false;
    }

    activeFlight = performFlight(targetId);

    try {
        return await activeFlight;
    } finally {
        activeFlight = null;

        const nextTarget = pendingTarget;
        pendingTarget = null;

        if (nextTarget) {
            void flyLessieTo(nextTarget).catch(console.warn);
        }
    }
}
