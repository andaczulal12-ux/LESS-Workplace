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
    "nav-admin"
]);

let isFlying = false;

export function initializeLessie() {
    const launcher = document.getElementById(
        "lessie-launcher"
    );

    if (!launcher) return;

    const icon = launcher.querySelector(
        ".lessie-icon"
    );

    if (!icon) return;

    const fairy = document.createElement("img");

    fairy.src = LESSIE_ASSET;
    fairy.alt = "";
    fairy.draggable = false;

    icon.replaceChildren(fairy);

    launcher.setAttribute(
        "aria-label",
        "Ask Lessie AI"
    );

    launcher.title = "Ask Lessie";
}

function wait(milliseconds) {
    return new Promise(resolve => {
        setTimeout(resolve, milliseconds);
    });
}

function getPosition(element, width, height) {
    const rect = element.getBoundingClientRect();

    return {
        x: Math.max(0, Math.min(
            window.innerWidth - width,
            rect.left + rect.width / 2 - width / 2
        )),
        y: Math.max(0, Math.min(
            window.innerHeight - height,
            rect.top + rect.height / 2 - height / 2
        ))
    };
}

function createFlyingFairy() {
    const fairy = document.createElement("div");

    fairy.className = "lessie-flying";
    fairy.setAttribute("aria-hidden", "true");

    const image = document.createElement("img");

    image.src = LESSIE_ASSET;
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
        x: Math.max(0, Math.min(
            window.innerWidth - fairy.offsetWidth,
            (start.x + destination.x) / 2 + 70
        )),
        y: Math.max(0,
            (start.y + destination.y) / 2 - 35
        )
    };

    const animation = fairy.animate([
        { transform: transform(start) },
        { transform: transform(middle, 14) },
        { transform: transform(destination) }
    ], {
        duration,
        easing: "ease-in-out",
        fill: "forwards"
    });

    await animation.finished;

    fairy.style.transform = transform(destination);

    animation.cancel();
}

export async function flyLessieTo(targetId) {
    if (isFlying) return false;

    if (!ALLOWED_TARGETS.has(targetId)) {
        return false;
    }

    const launcher = document.getElementById(
        "lessie-launcher"
    );

    const target = document.getElementById(targetId);

    if (
        !launcher ||
        !target ||
        !launcher.getClientRects().length ||
        !target.getClientRects().length
    ) {
        return false;
    }

    isFlying = true;

    let fairy = null;

    try {
        const reducedMotion = window.matchMedia(
            "(prefers-reduced-motion: reduce)"
        ).matches;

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

        const targetRect = target.getBoundingClientRect();

        const destination = {
            x: Math.max(0, Math.min(
                window.innerWidth - width,
                targetRect.right + 8
            )),
            y: Math.max(0, Math.min(
                window.innerHeight - height,
                targetRect.top +
                targetRect.height / 2 -
                height / 2
            ))
        };

        fairy.style.transform = transform(start);

        launcher.classList.add("lessie-away");

        await animateFlight(
            fairy,
            start,
            destination,
            1300
        );

        if (!target.isConnected) return false;

        fairy.style.transform = transform(
            destination, 0, -1
        );

        target.classList.add("lessie-target");

        await wait(2200);

        target.classList.remove("lessie-target");

        if (launcher.getClientRects().length) {
            const returnPosition = getPosition(
                launcher,
                width,
                height
            );

            await animateFlight(
                fairy,
                destination,
                returnPosition,
                1000
            );
        }

        return true;

    } finally {
        fairy?.remove();

        launcher.classList.remove("lessie-away");

        target.classList.remove("lessie-target");

        isFlying = false;
    }
}
