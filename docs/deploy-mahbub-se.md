# Publishing আমার বর্ণমালা at mahbub.se/primer

**Short answer:** yes, this works. mahbub.se stays exactly as it is, and the app is added as one new folder. Afterwards:

- **The website** keeps working at `https://mahbub.se`.
- **The app** opens at `https://mahbub.se/primer/`.

## How mahbub.se is served today

From your current setup:

- **Hosting:** mahbub.se is served by **Cloudflare Workers**, by a Worker named `anon`.
- **Source:** it serves the files of your **private** GitHub repository `anondo1969/anon`. The repository root is the website, with `.assetsignore` and a `wrangler.jsonc` that sets `not_found_handling: "404-page"`.
- **Deploying:** every push to `main` makes Cloudflare build and deploy the site.
- **robots.txt:** Cloudflare puts its own managed part first (AI crawlers blocked, everyone else allowed), then serves your `anon/robots.txt`. See [robots.txt](#robotstxt-who-may-read-the-site).

> This is Cloudflare, not Safespring: Safespring only runs your vLLM servers. If you have since moved the website to a Safespring server, skip to the **appendix** at the end.

## The plan

The app becomes a folder called `primer/` inside the website repository. Nothing else in the site changes.

```
anon/                      your website repository
├── index.html             mahbub.se (unchanged)
├── post.html, chapters/ … (unchanged)
├── _headers               new, optional: security headers for the app only
└── primer/                new: the app, served at mahbub.se/primer/
    ├── index.html
    ├── settings.html
    ├── sw.js
    └── css/ js/ data/ assets/
```

Only the files a browser needs go into `primer/`. The app's scripts, tests and docs stay in the app's own folder. The app is well within Cloudflare's limits: under 1,000 files, against a limit of 20,000 files per site and 25 MiB per file.

## Part 1: publish by hand (first time, about 15 minutes)

### Step 1: put the two folders side by side

```bash
cd ~/code                                    # or wherever you keep projects
ls                                           # you should see: amar-borno-mala  anon
git clone git@github.com:anondo1969/anon.git # only if anon is not there yet
```

### Step 2: refresh the app's content

```bash
cd ~/code/amar-borno-mala
python3 scripts/build_data.py
```

This checks the words, pictures and voices. It also refreshes the offline-cache stamp, so installed copies update themselves, and rewrites the list pages and `sitemap.xml` for search engines ([below](#search-engines-the-list-pages-and-sitemapxml)).

### Step 3: copy the web files into the website

```bash
python3 scripts/export_web.py ../anon/primer
```

It prints something like `900 files (60 MB) in …/anon/primer: 900 copied, 0 removed`. The folder becomes an exact copy of the app: files you deleted from the app are removed there too. For safety, the script only ever overwrites a folder it created itself.

### Step 4: check `.assetsignore` (once)

Open `anon/.assetsignore`. It lists files Cloudflare must not publish. It must not contain a pattern that matches files inside `primer/`, such as:
- `*.json`, `*.js`, `*.webp`, `*.m4a`, `*.svg` or `*.xml`;
- `data`, `assets`, `js` or `css`.

Your current entries (`.git`, `wrangler.jsonc` and the like) are fine.

### Step 5: add security headers for the app (once, recommended)

Open `anon/_headers`, or create it at the repository root; the name has no extension. Add this block:

```
# আমার বর্ণমালা at /primer
/primer/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: no-referrer
  Cross-Origin-Opener-Policy: same-origin
  X-Frame-Options: DENY
```

The app already carries its strict security policy inside its own pages, so nothing else is needed.

**Only if** the same `_headers` file already has a `/*` block that sets `Content-Security-Policy` or `Permissions-Policy`, add one more block. It stops the website's rules from also applying to the app, which needs the microphone for recording and `blob:` images for family photos:

```
/primer/*
  ! Content-Security-Policy
  ! Permissions-Policy
```

### Step 6: publish the website

```bash
cd ~/code/anon
git add primer _headers
git commit -m "Add আমার বর্ণমালা at /primer"
git push
```

Cloudflare builds and deploys it automatically, usually within a minute or two. To watch it, open the Cloudflare dashboard → **Workers & Pages** → **anon** → **Deployments**.

### Step 7: open it and check

Open **https://mahbub.se/primer/**, then check:

- [ ] **The website** at `https://mahbub.se` looks exactly as before.
- [ ] **The app** at `https://mahbub.se/primer/` shows the first card. `https://mahbub.se/primer` (without the slash) goes there too.
- [ ] **Sound:** the speaker button plays the word.
- [ ] **Settings:** the gear opens them (a tap, or a long press if you switched on the settings lock). The address becomes `/primer/settings`, which is Cloudflare's normal "pretty URL" and fine.
- [ ] **Menu:** the wooden button under the card opens সব বর্ণ, সংখ্যা, ছড়া ও খেলা (a tap, or a long press if you switched on the menu lock).
- [ ] **Recording:** a voice recording in settings makes the browser ask for the microphone.
- [ ] **Offline:** after one visit, switch the phone to airplane mode and reload. The app still works.
- [ ] **Home screen:** **Add to Home Screen** installs it, and it opens at `/primer/`.
- [ ] **The lists:** the links at the bottom of the welcome page open `/primer/bangla-alphabet-list/` and the others, with every picture, and `https://mahbub.se/primer/sitemap.xml` opens. Then do the search-engine steps ([below](#search-engines-the-list-pages-and-sitemapxml)), once.

## Part 2: publishing a new version later

Repeat steps 2, 3 and 6:

```bash
cd ~/code/amar-borno-mala
python3 scripts/build_data.py
python3 scripts/export_web.py ../anon/primer
cd ../anon && git add primer && git commit -m "primer: update" && git push
```

Installed copies update themselves the next time they are opened online.

Families' own words, pictures and voices live only in their own browser, so publishing never touches them.

## Part 3 (optional): publish automatically from the app's repository

Once the app has its own private GitHub repository, for example `anondo1969/amar-borno-mala`, every push can publish itself. The workflow is already in the app: `.github/workflows/publish-primer.yml`. It does steps 2, 3 and 6 for you, and it only ever changes `primer/` in the website repository.

1. **Push the app** to its own private repository, `main` branch.
2. **Create a token** that may write to the website repository:
   1. Go to GitHub → your avatar → **Settings** → **Developer settings** → **Personal access tokens** → **Fine-grained tokens** → **Generate new token**.
   2. Under **Repository access**, choose **Only select repositories** and pick `anondo1969/anon`.
   3. Under **Permissions**, set **Contents** to **Read and write**.
   4. Pick an expiry, for example one year, then generate and copy the token.
3. **Store the token in the app repository:** **Settings** → **Secrets and variables** → **Actions** → **New repository secret**. Name it `SITE_REPO_TOKEN` and paste the token.
4. **Publish:** push to `main`, or open **Actions** → **Publish to mahbub.se/primer** → **Run workflow**. The workflow commits the new `primer/` into `anon`, and Cloudflare deploys it as usual.

Without the secret, the workflow does nothing and says so. When the token expires, make a new one and replace the secret.

## Cloudflare: anything to change?

Normally **nothing**. There is no new DNS record, Worker, route or certificate: `/primer/` is simply part of the same website. Things worth knowing:

- **Pretty URLs:** Cloudflare redirects `…/settings.html` to `…/settings` and `…/primer` to `…/primer/`. The app is built for this. Its offline cache stores clean copies of redirected pages, and a test checks it (`tests/e2e/subpath.py`).
- **Security level:** if **I'm Under Attack** mode or Bot Fight Mode is on, a first visit can be challenged. The app may then load but not finish its offline download of sounds and pictures. If that happens, turn the mode off, or add a WAF custom rule that skips challenges when *URI Path starts with `/primer/`*.
- **Speed settings:** keep **Rocket Loader** off; it rewrites scripts. If the browser console shows blocked inline scripts, a Cloudflare feature is injecting them, such as email obfuscation or automatic Web Analytics. You can switch that off for `/primer/*` with a Configuration Rule. The app works either way.
- **robots.txt:** search engines and link previews may already read all of `/primer/`. The app needs only one more `Sitemap:` line ([robots.txt](#robotstxt-who-may-read-the-site)).

## robots.txt: who may read the site

`https://mahbub.se/robots.txt` is made of two parts:

1. **Cloudflare's part, first,** between `# BEGIN Cloudflare Managed content` and `# END Cloudflare Managed Content`. Cloudflare writes it from the dashboard's settings: **Security** → **Settings**, filter **Bot traffic** → **AI Crawler and Agent access policies** (Search, Agent and Training). Change it there, not in a file ([Cloudflare's guide](https://developers.cloudflare.com/bots/additional-configurations/managed-robots-txt/)). Today it:
   - lets every other crawler read everything (`User-agent: *`, `Allow: /`), with the content signals `search=yes,ai-train=no,use=reference`;
   - blocks AI training crawlers, such as GPTBot, ClaudeBot, CCBot and Google-Extended;
   - blocks the fetchers that AI assistants use when someone asks them about a page, such as ChatGPT-User, Claude-User and Perplexity-User, so an assistant cannot read the app for them;
   - also blocks a few others, among them GoogleOther and the search crawlers of Baidu and Huawei (Baiduspider, PetalBot).
2. **The website's own file, after it:** `anon/robots.txt` in the website repository. With the app it reads:

   ```
   User-agent: *
   Allow: /

   Sitemap: https://mahbub.se/sitemap.xml
   Sitemap: https://mahbub.se/primer/sitemap.xml
   ```

What this means for the app:

- **Search engines read all of it.** Googlebot, Googlebot-Image and Bingbot fall under `User-agent: *`, so they may read the app, the list pages and the pictures. No line for `/primer/` is needed. Never add a `Disallow` that covers `/primer/` or `/primer/assets/`, or Google Images loses the pictures.
- **The blocked Google names do not touch Search.** Google-Extended only governs use for Gemini, and GoogleOther is Google's crawler for one-off research. Google Search and Google Images use Googlebot.
- **Link previews work.** The preview bots of WhatsApp and Facebook (`facebookexternalhit`), X (`Twitterbot`), LinkedIn (`LinkedInBot`) and Slack (`Slackbot`) are not blocked, so shared links show the share card. If a preview still shows no picture, Cloudflare's **Bot Fight Mode** may be stopping the bot. Verified bots are normally let through; if not, add a WAF rule that skips bot protection when *URI Path starts with `/primer/`*. After a change, Facebook's **Sharing Debugger** (developers.facebook.com/tools/debug) fetches the card again and shows what it sees.
- **AI assistants:** to let them read the app when someone asks about it, allow agents in the same Cloudflare settings and keep training disallowed. Whether to do so is your choice.
- **The two `User-agent: *` groups,** Cloudflare's and yours, do no harm: crawlers merge groups with the same name. Your file could also be just the two `Sitemap:` lines.
- **robots.txt is a request,** which well-behaved crawlers follow. To really stop a crawler, use Cloudflare's **AI Crawl Control**.

## Search engines: the list pages and sitemap.xml

The app draws its cards with JavaScript, from data files, so a search engine sees few of its pictures. `build_data.py` therefore also writes every card as a plain page, for search engines and anyone browsing:

| Address | What it shows |
|---|---|
| `/primer/bangla-alphabet-list/` | স্বরবর্ণ, then ব্যঞ্জনবর্ণ: every card of each letter, in the app's order |
| `/primer/bangla-number-list/` | ১ to ১০০ |
| `/primer/bangla-rhyme-list/` | each rhyme with its title and author, then a card per verse |

- **What a card is there:** its picture, with the card's text below it (the word and its English meaning, the number, or the verse's lines). The picture's alt text says the same. The pages use the app's own files, so nothing extra is published.
- **The top and the bottom of each page:** the app's own card, as at the top of the about page (its picture, name and lead), then three buttons, as in the app's menu: আমার বর্ণমালার স্লেটে যাই, অ্যাপ সেটিংস and কেনো এই অ্যাপ?, and the links to the three lists, all centred. Their words are the app's own (`about.kicker`, `about.app_name`, `about.lead`, `about.last_app_link`, `card-and-menu.boroder_setings`, `card-and-menu.oyap_somporke`), and their look comes from `css/about.css`, so changing them there changes them here too.
- **Where they are linked:** quietly, at the very bottom of the welcome and about pages. Their place and look are in `index.html`, `about.html` and `css/about.css` (`.catalogue-links`); the pages themselves in `scripts/catalogue.py` and `css/catalogue.css`; their words in `text/texts.json` (`catalogue`).
- **`primer/sitemap.xml`** lists the welcome page, the about page and the three lists, each with its pictures (the image sitemap Google reads). The site's address comes from the canonical link in `index.html`.
- **Always current:** every run of `build_data.py` rewrites them from the data, and `export_web.py` copies them. Do not edit them by hand. Families' own pictures and words never appear there; they never leave their devices.

**Once, after the first publish with them:**

1. **Point crawlers to the sitemap:** add `Sitemap: https://mahbub.se/primer/sitemap.xml` to `anon/robots.txt`, below the website's own `Sitemap:` line, as shown in [robots.txt](#robotstxt-who-may-read-the-site) above. Sitemaps are named in the `robots.txt` at the root of the website, not in `primer/`, and one `robots.txt` may name several. Edit only your file: Cloudflare adds its part by itself.

   The website's own sitemap, `https://mahbub.se/sitemap.xml`, need not list the app's pages, since the app's sitemap does. If it does list them, it should name `https://mahbub.se/primer/` and `https://mahbub.se/primer/about`, not the old `https://mahbub.se/primer/welcome`, which only forwards.
2. **Tell Google.** In **Google Search Console** (search.google.com/search-console), add the website if it is not there yet: a **Domain** property for `mahbub.se`, confirmed with the DNS record it shows, which you add in Cloudflare → **DNS**. Then open **Sitemaps**, enter `https://mahbub.se/primer/sitemap.xml` (if the box already shows `https://mahbub.se/`, type only `primer/sitemap.xml`) and press **Submit**.
3. **Ask for a first visit** (optional): **URL Inspection** → `https://mahbub.se/primer/bangla-alphabet-list/` → **Request indexing**. Do the same for the number and rhyme lists.
4. **Bing** (optional): in **Bing Webmaster Tools** (bing.com/webmasters), import the website from Google Search Console. The import brings its sitemaps along.

Google reads the sitemap again by itself, so later publishes need nothing more. Pictures can take days to weeks to appear in Google Images. **Sitemaps** shows when the file was last read and how many pages it found; **Pages** shows which are indexed.

## Undo

Delete the `primer/` folder, the `/primer/*` block in `_headers` and the line `Sitemap: https://mahbub.se/primer/sitemap.xml` in `robots.txt` from `anon`, then commit and push. The app disappears, and the website is exactly as it was.

## Troubleshooting

| What you see | Why, and what to do |
|---|---|
| `mahbub.se/primer/` shows your website's 404 page | The files are not deployed yet. Check that `primer/index.html` is in the `anon` repository on GitHub, and that the latest Cloudflare deployment succeeded. Then check `.assetsignore` (step 4). |
| The page loads without pictures or sounds | Open the browser console. If files answer 404, see step 4. If they are blocked, see "Security level" above. |
| Recording fails on every device, or Chrome says "এই ওয়েবসাইট নিজেই মাইক্রোফোন বন্ধ রেখেছে" | The website forbids the microphone with a `Permissions-Policy` header. Check: `curl -sI https://mahbub.se/primer/ | grep -i permissions-policy`. If it lists `microphone=()`, add the second `_headers` block from step 5 (`! Permissions-Policy` for `/primer/*`), push, and check again. |
| Recording fails on one device only | That device or browser has refused the microphone. The app shows the steps for it under the row; see the runbook, section 7.6. |
| An installed copy shows an old version | Open it once while online, then close and reopen it. Step 2 must have been run before the export. |
| The Cloudflare build fails with a file over 25 MiB | A very large picture or recording: shrink it. `export_web.py` warns about such files. |
| Search Console says the sitemap "Couldn't fetch", or a page is "Blocked by robots.txt" | Open `https://mahbub.se/primer/sitemap.xml` and `https://mahbub.se/robots.txt` in a browser. The sitemap must open, and no `Disallow` for `User-agent: *` or Googlebot may cover `/primer/` ([robots.txt](#robotstxt-who-may-read-the-site)). A new sitemap can show "Couldn't fetch" for a day or so. **URL Inspection** → **Test live URL** shows what Google sees. |
| A shared link shows no picture | See "Link previews work" under [robots.txt](#robotstxt-who-may-read-the-site): Bot Fight Mode, then Facebook's Sharing Debugger. A platform can also keep an old preview for a while. |

## Appendix: if the website runs on a Safespring server (nginx)

Use this instead of steps 4 to 6 if mahbub.se is served by nginx on a Safespring virtual machine. The idea is the same: the app lives in its own folder, and nginx serves it at `/primer/` next to the untouched website.

**1. Make a folder for the app** on the server. It must be outside the website's own folder, so the website's deploys can never delete it:

```bash
sudo mkdir -p /var/www/primer && sudo chown "$USER" /var/www/primer
```

**2. Copy the app** from your computer:

```bash
cd ~/code/amar-borno-mala
python3 scripts/build_data.py
python3 scripts/export_web.py /tmp/primer-export
rsync -av --delete /tmp/primer-export/ YOUR_USER@YOUR_SERVER:/var/www/primer/
```

**3. Tell nginx about it.** In the existing `server { … server_name mahbub.se; … }` block, add:

```nginx
location = /primer { return 301 /primer/; }

location ^~ /primer/ {
    root /var/www;                      # serves /var/www/primer/…
    index index.html;
    try_files $uri $uri/ =404;
    add_header Cache-Control "no-cache" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "no-referrer" always;
    add_header Cross-Origin-Opener-Policy "same-origin" always;
    add_header X-Frame-Options "DENY" always;
    add_header Permissions-Policy "microphone=(self), camera=(self)" always;
}
```

- **Header inheritance:** an `add_header` inside a `location` replaces all `add_header` lines from the server block. If the server block sets `Strict-Transport-Security`, repeat that line here.
- **Pictures, sounds and the manifest:** nginx's standard `mime.types` already knows `.webp` and `.m4a`. For the manifest, check `curl -I https://mahbub.se/primer/manifest.webmanifest`. If it does not say `application/manifest+json`, add `application/manifest+json webmanifest;` to `/etc/nginx/mime.types`.

**4. Reload nginx** and check, as in step 7:

```bash
sudo nginx -t && sudo systemctl reload nginx
```

HTTPS must already be set up for mahbub.se; the microphone only works over HTTPS. To automate this from GitHub, keep the workflow from Part 3 but replace its last two steps with an `rsync` over SSH. For that, store an SSH key, the host and the user as repository secrets.
