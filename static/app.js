const $ = (selector) => document.querySelector(selector);
document
  .querySelectorAll("[data-open]")
  .forEach((el) => (el.onclick = () => $("#" + el.dataset.open).showModal()));
document
  .querySelectorAll(".close")
  .forEach((el) => (el.onclick = () => el.closest("dialog").close()));
document
  .querySelectorAll(".thumbs img")
  .forEach(
    (img) => (img.parentNode.onclick = () => ($(".big img").src = img.src)),
  );
if ($("#search")) {
  $("#search").onsubmit = (event) => {
    if (event.submitter?.name === "kind") $("#kind").disabled = true;
  };
}
if ($("#chatForm")) {
  const chat = $("#chat"),
    form = $("#chatForm");
  const bottom = () => (chat.scrollTop = chat.scrollHeight);
  bottom();
  async function refresh() {
    const res = await fetch("?fragment=1");
    if (res.redirected || !res.ok) {
      location.reload();
      return;
    }
    const html = await res.text();
    if (chat.innerHTML !== html) {
      chat.innerHTML = html;
      bottom();
    }
  }
  const socket = new WebSocket(
    (location.protocol === "https:" ? "wss://" : "ws://") +
      location.host +
      "/ws/claims/" +
      location.pathname.split("/")[2] +
      "/",
  );
  socket.onmessage = () => refresh().catch(() => {});
  setInterval(() => {
    if (!document.hidden) refresh().catch(() => {});
  }, 12000);
  form.onsubmit = async (event) => {
    event.preventDefault();
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      const res = await fetch(form.action, {
        method: "POST",
        body: new FormData(form),
      });
      if (!res.ok || new URL(res.url).pathname !== location.pathname)
        throw Error();
      form.reset();
      $("#failure").textContent = "";
      await refresh();
    } catch {
      $("#failure").textContent = "Check the conversation before trying again.";
    } finally {
      button.disabled = false;
    }
  };
}

const reveal = document.querySelector("#show-pass");
if (reveal) {
  const password = document.querySelector("#id_password");
  reveal.parentElement.hidden = false;
  reveal.addEventListener("change", () => {
    password.type = reveal.checked ? "text" : "password";
  });
}

const fitPhoto = document.querySelector(".fit-photo");
if (fitPhoto) {
  fitPhoto.hidden = false;
  fitPhoto.addEventListener("click", () => {
    const full = fitPhoto.closest(".big").classList.toggle("full");
    fitPhoto.textContent = full ? "Fill frame" : "Show full photo";
  });
}

document.querySelectorAll('.credentials input[type=password]').forEach(input => {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'showPassword';
  button.textContent = 'Show';
  button.setAttribute('aria-controls', input.id);
  button.setAttribute('aria-label', 'Show ' + input.labels[0].textContent.toLowerCase());
  button.onclick = () => {
    const visible = input.type === 'password';
    input.type = visible ? 'text' : 'password';
    input.classList.toggle('revealed', visible);
    button.textContent = visible ? 'Hide' : 'Show';
    button.setAttribute('aria-label', button.textContent + ' ' + input.labels[0].textContent.toLowerCase());
  };
  input.after(button);
});
