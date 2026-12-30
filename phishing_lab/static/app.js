document.addEventListener("click", event => {
  if (event.target.closest("[data-print]")) window.print();
});

document.addEventListener("submit", event => {
  const form = event.target;
  if (!form.matches("[data-ai]")) return;
  form.querySelector("button").disabled = true;
  form.querySelector(".ai-progress").textContent = "Modelul local generează scenariul…";
});

window.addEventListener("pageshow", () => {
  for (const form of document.querySelectorAll("[data-ai]")) {
    form.querySelector("button").disabled = false;
    form.querySelector(".ai-progress").textContent = "";
  }
});

function initializeLessonStory(root) {
  const story = root.querySelector("[data-lesson-story]");
  if (!story) return;

  const steps = [...story.querySelectorAll("[data-story-step]")];
  if (!steps.length) return;
  const quiz = story.querySelector("form");
  const progress = story.querySelector("[data-story-progress]");
  const segments = [...progress.querySelectorAll(".story-track span")];
  const counter = progress.querySelector("[data-story-count]");
  const previous = story.querySelector("[data-story-back]");
  const next = story.querySelector("[data-story-next]");
  const finish = story.querySelector("[data-story-finish]");
  let index = 0;

  function showStep(position, focusHeading = false) {
    index = position;
    const active = steps[index];
    steps.forEach((step, stepIndex) => { step.hidden = stepIndex !== index; });
    segments.forEach((segment, stepIndex) => {
      segment.classList.toggle("complete", stepIndex < index);
      segment.classList.toggle("current", stepIndex === index);
    });
    counter.textContent = `${story.dataset.storyLabel} ${index + 1} din ${steps.length}`;
    previous.disabled = index === 0;
    next.hidden = index === steps.length - 1;
    finish.hidden = !next.hidden;
    if (focusHeading) active.querySelector("h2, legend").focus();
  }

  function firstUnanswered() {
    return steps.findIndex(step => !step.querySelector("input:checked"));
  }

  previous.addEventListener("click", () => showStep(index - 1, true));
  next.addEventListener("click", () => {
    const currentInput = steps[index].querySelector("input[required]");
    if (currentInput && !currentInput.reportValidity()) return;
    showStep(index + 1, true);
  });
  quiz?.addEventListener("invalid", event => {
    const position = steps.indexOf(event.target.closest("[data-story-step]"));
    if (position !== -1 && steps[position].hidden) showStep(position);
  }, true);

  previous.hidden = false;
  progress.hidden = false;
  const resume = story.hasAttribute("data-story-resume") ? firstUnanswered() : -1;
  showStep(resume === -1 ? 0 : resume);
}

initializeLessonStory(document);

const sidebarNav = document.querySelector(".work-nav");
const content = document.querySelector("#main[data-workspace-user]");

if (sidebarNav && content) {
  const logoutTokenSelector = '.sidebar-account input[name="csrf_token"]';
  const routeOf = url => url.pathname + url.search;
  const scrollPositions = new Map();
  let visibleRoute = routeOf(location);
  let pending = null;

  function cancelSidebarLoad() {
    pending?.abort();
    pending = null;
    content.removeAttribute("aria-busy");
  }

  async function loadSidebarPage(url, fromHistory = false) {
    scrollPositions.set(visibleRoute, window.scrollY);
    cancelSidebarLoad();
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 8000);
    pending = controller;
    content.setAttribute("aria-busy", "true");

    try {
      const response = await fetch(url, { signal: controller.signal, headers: { Accept: "text/html" } });
      if (!response.ok || response.redirected) throw new Error("Workspace navigation requires a full load");

      const page = new DOMParser().parseFromString(await response.text(), "text/html");
      if (pending !== controller) return;
      const next = page.querySelector("#main[data-workspace-user]");
      const activeLink = page.querySelector('.work-nav [aria-current="page"]');
      const logoutToken = page.querySelector(logoutTokenSelector);
      if (next?.dataset.workspaceUser !== content.dataset.workspaceUser || !activeLink || !logoutToken) {
        throw new Error("Workspace session changed");
      }

      if (!fromHistory && url.href !== location.href) {
        history.scrollRestoration = "manual";
        history.pushState(null, "", url);
      }

      // Keep the shared shell mounted and install the new HTML only once it is ready.
      content.replaceChildren(...next.childNodes);
      initializeLessonStory(content);
      document.title = page.title;
      document.querySelector(logoutTokenSelector).value = logoutToken.value;
      for (const link of sidebarNav.querySelectorAll("a[href]")) {
        if (link.getAttribute("href") === activeLink.getAttribute("href")) {
          link.setAttribute("aria-current", "page");
        } else {
          link.removeAttribute("aria-current");
        }
      }

      visibleRoute = routeOf(url);
      content.focus({ preventScroll: true });
      window.scrollTo({
        top: fromHistory ? (scrollPositions.get(visibleRoute) ?? 0) : 0,
        left: 0,
        behavior: "instant",
      });
    } catch {
      if (pending === controller) {
        if (fromHistory) location.replace(url);
        else location.assign(url);
      }
    } finally {
      clearTimeout(timeout);
      if (pending === controller) {
        pending = null;
        content.removeAttribute("aria-busy");
      }
    }
  }

  sidebarNav.addEventListener("click", event => {
    const link = event.target.closest("a[href]");
    if (!link || link.target || link.hasAttribute("download") || event.defaultPrevented ||
        event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;

    const url = new URL(link.href);
    if (url.origin !== location.origin || url.hash) return;

    event.preventDefault();
    loadSidebarPage(url);
  });

  window.addEventListener("popstate", () => {
    const url = new URL(location.href);
    if (routeOf(url) === visibleRoute) cancelSidebarLoad();
    else loadSidebarPage(url, true);
  });
  document.addEventListener("submit", cancelSidebarLoad);
  window.addEventListener("pagehide", cancelSidebarLoad);
}
