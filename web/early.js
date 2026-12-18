// Starts the data downloads before the 3D libraries load, so both arrive in parallel. app.js picks these up once.
window.__early = {};
["data/countries.json", "data/events.json", "data/places.json", "data/entities.json", "data/meta.json", "imagery/meta.json",
 "site.json", "data/activity.json", "data/social.json"].forEach(u => {
  window.__early[u] = fetch(u, { cache: "no-cache" }).then(r => r.ok ? r.json() : null).catch(() => null);
});
