// Settings for the edition this page serves, rendered by Django into
// <script id="app-config" type="application/json"> (spells/views.py app_config).
// Paths include the edition's URL prefix, e.g. apiBase is /5e/api/.
let config = null;

export const getConfig = () => {
  if (!config) {
    config = JSON.parse(document.getElementById('app-config').textContent);
  }
  return config;
};

// For tests.
export const resetConfig = () => {
  config = null;
};
