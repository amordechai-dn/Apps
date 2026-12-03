# Apps

Shared public hosting for Osh, MMP / MonPeak, HomeStock and Italy.

- [Publishing contract](PUBLISHING.md)
- [Agent ownership and safety rules](AGENTS.md)
- [Public site](https://amordechai-dn.github.io/Apps/)

Each app agent owns its folder: `osh/`, `mmp/`, `homestock/`, or `italy/`. One shared GitHub Pages workflow deploys their combined assets. Initially no apps are migrated; existing app sites are unchanged.

Private source and user data stay in the appropriate private repository when needed. Public-only apps do not require an additional private repository. Never put user sync data or credentials in this public repo.

No dependencies or framework: `npm run check`, `npm test`, then `npm run build`. Output is `.site/`. Optional public app-specific development files in `<slug>/.dev/` are excluded from Pages.
