## Aether player website

Run `python3 -m http.server 8080 --directory website` and visit
http://localhost:8080. Publish only the website directory as static files.
Run `python3 website/sync.py` after changing RPG classes or regions.
The Mongolian guide copies commands for use in Discord. No bot credentials are needed.

## Firebase Hosting
Static frontend only. No database, Functions, Firebase SDK or login is required for visitors.
From the repository root, use the Firebase CLI with a dedicated Spark project.
Check the target before deploying because Hosting replaces its current release.

    firebase login
    firebase projects:list
    firebase emulators:start --only hosting --project demo-aether
    firebase deploy --only hosting --project YOUR_PROJECT_ID
