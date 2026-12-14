# Aether — React frontend

Use Node.js 22.12+ or Node.js 24. From this directory run:

    npm ci
    npm run dev

Run `npm run build` and `npm run preview` to test the production bundle.
Only the static output in `website/dist` is served. No backend or private keys are needed.

Run `python3 sync.py` after editing the bot's class or region JSON. Commit the regenerated catalog.js.
Update the Discord invite in app.js before it expires. Public counts refresh every two minutes while visible.

For Firebase Hosting, build first, then run from the repository root:

    firebase emulators:start --only hosting --project demo-aether

To publish an approved build use `firebase deploy --only hosting --project aether-c1915`.
The site is explicitly set to aether-bot.
