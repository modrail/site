/* runedeck site script: a copy button on every shell block.

   A block gets the button when its code element is language-sh, or when
   the pre carries data-copy. The button copies the text without the "$ "
   prompts. Without JavaScript no button appears, so no dead control
   remains. */
(() => {
    "use strict";

    function copyText(code) {
        return code.textContent.replace(/^\$ /gm, "").trimEnd();
    }

    function addCopy(pre, code) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "copy";
        button.textContent = "copy";
        button.setAttribute("aria-label", "Copy the commands");
        const status = document.createElement("span");
        status.className = "visually-hidden";
        status.setAttribute("aria-live", "polite");
        button.addEventListener("click", async () => {
            try {
                await navigator.clipboard.writeText(copyText(code));
                button.textContent = "copied";
                button.dataset.state = "copied";
                status.textContent = "Copied to the clipboard";
            } catch {
                button.textContent = "select and copy";
            }
            setTimeout(() => {
                button.textContent = "copy";
                delete button.dataset.state;
                status.textContent = "";
            }, 1600);
        });
        const bar = pre.closest(".window")?.querySelector(".window-bar");
        if (bar) {
            bar.append(button, status);
            return;
        }
        // a bare block: wrap it so the button stays put while the code scrolls
        const wrap = document.createElement("div");
        wrap.className = "code-wrap";
        pre.replaceWith(wrap);
        wrap.append(pre, button, status);
    }

    for (const code of document.querySelectorAll("pre > code")) {
        const pre = code.parentElement;
        if (code.classList.contains("language-sh") || pre.hasAttribute("data-copy")) {
            addCopy(pre, code);
        }
    }
})();
