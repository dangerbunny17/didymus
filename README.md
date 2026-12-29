<img src=".github/icon.svg" width="96" alt="A carpenter's square and a spear">

# DIDYMUS

Comprehensive Network Test.

```text
      ██████  ██ ██████  ██    ██ ███    ███ ██    ██ ███████
      ██   ██ ██ ██   ██  ██  ██  ████  ████ ██    ██ ██
      ██   ██ ██ ██   ██   ████   ██ ████ ██ ██    ██ ███████
      ██   ██ ██ ██   ██    ██    ██  ██  ██ ██    ██      ██
      ██████  ██ ██████     ██    ██      ██  ██████  ███████

      "Unless I see the nail marks... I will not believe."
      John 20:25
```

> This project was vibecoded — built with Claude (Anthropic) as the implementation engine.
> The product vision, design, and workflow logic are human; the code is AI-assisted.

## Why

Internet providers know the addresses of the popular speed tests, so they can make those look faster than everything else. DIDYMUS stays away from Ookla and Netflix and downloads from regular hosting companies near you, plus an ordinary public download site. You can add your own server too.

## Run it

You need Python 3.8 or later, on Windows, Linux or macOS.

```text
git clone https://github.com/dangerbunny17/didymus.git
cd didymus
python didymus.py
```

The whole program is `didymus.py`, so you can also just download that one file. On Linux and macOS the command is usually `python3`.

## The tests

Pick one with the arrow keys and Enter, or press its key.

| Key | Test | Time | What it does |
|---|---|---|---|
| 1 | Full test | 100 s | Runs the network, speed, path, world, tamper and call tests |
| 2 | Quick test | 15 s | Network check and one short speed test |
| 3 | Network check | 5 s | Looks at your adapter, Wi-Fi, DNS, clock and ping |
| 4 | Speed test | 80 s | Download, upload, and how much they slow everything else down |
| 5 | Live ping | no limit | Draws a graph and logs every drop until you stop it |
| 6 | Throttle hunter | 90 s | Checks if a long download gets slower |
| 7 | Path | 5 s | Shows every hop to an address, where it is and who owns it |
| 8 | World ping | 3 s | Pings 11 cities |
| 9 | Tamper check | 5 s | Checks if something is changing your DNS or web traffic |
| 0 | Call test | 12 s | Counts lost and late packets, like on a voice call |

The full test fits on one screen if your window is at least 166 columns by 42 lines. If it's smaller, the view follows the test that's running, and you can scroll with the arrow keys, PgUp, PgDn or the mouse wheel. End takes you back to the current test. A really small window gets a plain list. If you don't want colors, set `NO_COLOR=1`.

In the path test, a step that says "no reply" is usually fine. Some routers pass your traffic along but don't answer pings themselves. The places come from two free databases, so treat them as a good guess. If the two disagree on the country, or the ping is too fast for the distance, DIDYMUS leaves the place empty. In the full test there's no room for places, so it doesn't look them up.

## What the dots mean

Some tests end with a green, orange or red dot. They only look at the run you just did, because a laptop moves between networks and old results would confuse things.

| Test | Green | Orange | Red |
|---|---|---|---|
| Ping | No loss, or one server lost some | | More than one server lost some |
| Delay under load | Rises less than 30 ms | 30 to 99 ms | 100 ms or more |
| Call test | Up to 1 % lost or late, 30 ms jitter, 300 ms delay | More than that | More than 5 %, 60 ms or 800 ms |
| Tamper check | Nothing found | Nothing found, but some checks got no reply | Found something, and says what |
| Throttle hunter | Fell less than 20 % | 20 to 49 % | 50 % or more |

Take these as a strong hint. A busy network can look just like throttling, so run it again later before you blame your provider.

## How it picks servers

It asks Cloudflare which country you're in, then times the servers in your part of the world and uses the two closest, from different companies if it can. Cloudflare's nearest site is always the third. There are about 100 servers on the list, in 60 cities, and if one is down the next closest takes over.

It remembers the choice for 30 days, and looks again if you move or update. You can make it look again or lock the ones you have in Settings. DataPacket only gets picked if it's a lot closer than the rest, because it was slow when we measured it (24 Mbps on a 300 Mbps connection).

## Add your homelab

You can put a big file on your own server and test against that. At home it tells you how fast your local network is, and away from home it tells you your home upload speed. It gets its own line and doesn't count toward the average.

First make a 1 GB file, in a folder with nothing else in it, because the whole folder gets shared:

```text
python -c "import os; f=open('1GB.bin','wb'); [f.write(os.urandom(1000000)) for _ in range(1000)]; f.close()"
```

Then share the folder. Python is the quickest way, but only use it inside your own network:

```text
python -m http.server 8080
```

Docker is better for a NAS or anything that's always on:

```text
docker run -d --name speedfile --restart unless-stopped -p 8080:80 -v /path/to/folder:/usr/share/nginx/html:ro nginx:alpine
```

With either of those, the address is `http://YOUR-SERVER-IP:8080/1GB.bin`. If you already run Caddy with your own domain, add this and use `https://speed.example.com/1GB.bin`:

```text
speed.example.com {
    root * /path/to/folder
    file_server
}
```

Paste the address into Settings > Homelab file, and DIDYMUS checks that it works.

To reach it away from home, a VPN like Tailscale or WireGuard is the safer choice, because nothing is open to the internet. If you use a public domain, anyone with the address can download the file and eat your upload, so give it a name that's hard to guess. It can't be behind a login, because DIDYMUS doesn't send a password.

## Settings

Settings is where you add your homelab and any devices you want in the network check, like a NAS. You can also change how long each speed test runs (8 seconds normally) and how many connections it uses (6 normally).

Everything is saved in the `.didymus` folder in your home folder, away from the code, so it never ends up on GitHub. If you used this when it was called THIRD SEAL, your old settings and history move over the first time you run it.

If you want your settings to travel with the program, put a file named `didymus_private.json` next to `didymus.py`. Git ignores it, and you can leave out either line:

```json
{
  "homelab": "https://speed.example.com/1GB.bin",
  "servers": "fixed"
}
```

`"servers": "fixed"` skips the search and always uses the same servers in Ashburn, Virginia.

## Updates

When you open the menu, DIDYMUS looks at GitHub for a new version. You won't see anything unless there is one. If there is, it shows what changed and lets you update, wait until tomorrow, or skip that version.

If you cloned the repo, updating runs `git pull`. If you only downloaded the file, it tries out the new one first and then swaps it in. Your settings and history stay either way.

To stop that, set Settings > Ask about updates to never. You can still check yourself with Settings > Check for updates or `python didymus.py --update`. Running a test from a command never checks.

## Commands

Every test has a command too, which is handy for scripts. `--no-wait` makes it close when it's done.

```text
python didymus.py --full --no-wait
python didymus.py --path example.com
python didymus.py --add NAS 192.168.1.50
python didymus.py --help
```

## Data use

A speed test moves as much data as your connection can handle, so a faster connection uses more. A full test is about 0.6 GB at 100 Mbps and about 6 GB at 1 Gbps, and the throttle hunter uses more than one speed test. Watch out on a mobile plan. The downloads stay in memory and never get written to your drive.

## Privacy

There's no account, and your results never leave your computer. To remove everything, delete the `.didymus` folder and the program.

The tests do have to talk to other servers, and those can see your public address, the same as any website you visit:

| Test | Who it contacts |
|---|---|
| Speed | Cloudflare, DataPacket, Vultr, Hetzner, RackNerd, SpeedyPage, Linux download sites |
| Ping, DNS and clock | Cloudflare, Google, Quad9 |
| World ping | Servers in 11 cities, some at Amazon and Microsoft |
| Path | Team Cymru, to look up who owns each hop. Test 7 also sends the address of each hop to ipinfo.io and ipwho.is, to find where it is |
| Tamper check | Mozilla, and three public websites |
| Call test | Cloudflare, Google |
| Update check | GitHub, when you open the menu, unless you turn it off |
