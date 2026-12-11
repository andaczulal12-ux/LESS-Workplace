import { navigateTo } from "./navigation.js";
import { flyLessieTo } from "./lessie.js";

const TARGETS = Object.freeze({
    "header-search": null,
    "header-notifications": null,
    "header-profile": null,

    "guide-clock-in": "time",
    "guide-clock-out": "time",
    "guide-start-break": "time",
    "guide-end-break": "time",

    "current-password": "profile",
    "profile-name": "profile",
    "guide-profile-photo": "profile",
    "guide-dark-mode": "profile",
    "guide-light-mode": "profile",
    "guide-logout": "profile",

    "guide-new-chat": "messages",
    "guide-send-message": "messages",
    "guide-attach-file": "messages",

    "guide-upload-document": "hr"
});

function isVisible(element) {
    if (!element || !element.isConnected) {
        return false;
    }

    if (element.closest("[hidden]")) {
        return false;
    }

    const style = getComputedStyle(element);

    return (
        element.getClientRects().length > 0 &&
        style.visibility !== "hidden" &&
        style.display !== "none"
    );
}

function waitForTarget(id, timeout = 5000) {
    return new Promise(resolve => {
        const started = Date.now();

        function check() {
            const element = document.getElementById(id);

            if (isVisible(element)) {
                resolve(element);
                return;
            }

            if (Date.now() - started >= timeout) {
                resolve(null);
                return;
            }

            setTimeout(check, 100);
        }

        check();
    });
}

function unavailableMessage(id) {
    if (
        id === "guide-send-message" ||
        id === "guide-attach-file"
    ) {
        return "Select a conversation first.";
    }

    if (
        id === "guide-clock-in" ||
        id === "guide-clock-out" ||
        id === "guide-start-break" ||
        id === "guide-end-break"
    ) {
        return "This action is not currently visible for your working status.";
    }

    return "This feature is currently unavailable.";
}

export function isGuideTarget(id) {
    return Object.hasOwn(TARGETS, id);
}

export async function guideToTarget(id) {
    if (!isGuideTarget(id)) {
        return {
            success: false,
            message: "Invalid navigation target."
        };
    }

    const page = TARGETS[id];

    if (page) {
        const allowed = navigateTo(page);

        if (!allowed) {
            return {
                success: false,
                message: "You cannot access this page."
            };
        }
    }

    const element = await waitForTarget(id);

    if (!element) {
        return {
            success: false,
            message: unavailableMessage(id)
        };
    }

    if (element.matches(":disabled")) {
        return {
            success: false,
            message: "This action is currently disabled."
        };
    }

    element.scrollIntoView({
        behavior: "smooth",
        block: "center",
        inline: "nearest"
    });

    await new Promise(resolve => {
        setTimeout(resolve, 400);
    });

    const success = await flyLessieTo(id);

    return {
        success: Boolean(success),
        message: success
            ? "Here it is!"
            : "Lessie could not complete the guidance."
    };
}
