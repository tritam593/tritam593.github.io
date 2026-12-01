/* Theme switcher và tìm kiếm client-side trên search-index.json. */
document.addEventListener("DOMContentLoaded", () => {
  const toggle = document.getElementById("theme-toggle");
  toggle?.addEventListener("click", () => {
    const theme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("theme", theme);
  });

  const input = document.getElementById("blog-search");
  if (!input) return;
  const list = document.getElementById("post-list");
  const status = document.getElementById("search-status");

  fetch("/search-index.json").then((response) => response.json()).then((posts) => {
    const escapeHTML = (value) => String(value).replace(/[&<>"']/g, (c) =>
      ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);
    const render = (items) => {
      list.innerHTML = items.map((post) => {
        const tags = (post.tags || []).map((tag) => `<span class="tag">${escapeHTML(tag)}</span>`).join(" ");
        const topic = post.topic
          ? ` · <a class="topic-badge" href="${post.topic_url}">${escapeHTML(post.topic)}</a>`
          : "";
        return `<article class="post-card"><div class="post-meta">${escapeHTML(post.date)}${topic} ${tags}</div>
          <h3><a href="${post.url}">${escapeHTML(post.title)}</a></h3>
          <p>${escapeHTML(post.description || post.text.slice(0,180))}</p>
          <a class="read-link" href="${post.url}">Read article →</a></article>`;
      }).join("") || "<p>No matching articles found.</p>";
      status.textContent = `Showing ${items.length} of ${posts.length} articles`;
    };
    input.addEventListener("input", () => {
      const q = input.value.trim().toLowerCase();
      render(posts.filter((p) => [p.title, p.description, p.topic, p.text, ...(p.tags || [])]
        .join(" ").toLowerCase().includes(q)));
    });
  }).catch(() => { status.textContent = "Search index is unavailable."; });
});