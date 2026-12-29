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

Internet providers can recognize the popular speed tests and treat them differently. DIDYMUS uses ordinary hosting companies near you instead of Ookla or Netflix.

## Run it

Python 3.8 or later. Windows, Linux and macOS.

```text
git clone https://github.com/dangerbunny17/didymus.git
cd didymus
python didymus.py
```

You only need `didymus.py`. On Linux and macOS, use `python3`.

## Tests

| Key | Test | Time | What it measures |
|---|---|---|---|
| 1 | Full test | 2 min | Network, speed, path, world, tamper, call |
| 2 | Quick test | 25 s | Network check, short speed test |
| 3 | Network check | 15 s | Adapter, Wi-Fi, DNS, clock, ping |
| 4 | Speed test | 80 s | Download, upload, delay under load |
| 5 | Live ping | no limit | Graph, logs each drop |
| 6 | Throttle hunter | 90 s | Does a long download slow down? |
| 7 | Path | 15 s | Each hop, and who owns it |
| 8 | World ping | 10 s | Delay to 11 cities |
| 9 | Tamper check | 5 s | Is your DNS or web traffic changed? |
| 0 | Call test | 12 s | Lost and late packets |

The full test fits on one screen at 166 x 42. In a smaller window, scroll with the arrow keys, PgUp, PgDn or the mouse wheel. End goes back to the current test. Below 65 x 15, the results are a plain list.

For no colors, set `NO_COLOR=1`.

## Verdicts

| Test | Green | Orange | Red |
|---|---|---|---|
| Ping | No loss, or loss at one server | | Loss at more servers |
| Delay under load | Under 30 ms more | 30 to 99 ms | 100 ms or more |
| Call test | Up to 1 % lost or late, 30 ms jitter, 300 ms delay | More than that | More than 5 %, 60 ms or 800 ms |
| Tamper check | No sign | Some checks got no reply | Any sign |
| Throttle hunter | Fell less than 20 % | 20 to 49 % | 50 % or more |

A verdict is a hint, not proof. A busy network can look like throttling.

## Servers

DIDYMUS uses the two closest of about 100 servers in 61 cities, plus Cloudflare. It keeps them for 30 days, or until you move. If one fails, it uses the next. You can search again or lock them in **Settings**.

DataPacket is used only if it is much closer, because it measured slow (24 Mbps on a 300 Mbps connection).

## Homelab

Test against a file on your own server. At home, this measures your local network. Away from home, it measures your home upload. It is not part of the average.

1. Make a 1 GB file in an empty folder:

   ```text
   python -c "import os; f=open('1GB.bin','wb'); [f.write(os.urandom(1000000)) for _ in range(1000)]; f.close()"
   ```

2. Share the folder in one of these ways:

   ```text
   # Python, for your own network only
   python -m http.server 8080

   # Docker
   docker run -d --name speedfile --restart unless-stopped -p 8080:80 -v /path/to/folder:/usr/share/nginx/html:ro nginx:alpine

   # Caddy, with your own domain
   speed.example.com {
       root * /path/to/folder
       file_server
   }
   ```

3. Add the address in **Settings > Homelab file**, for example `http://YOUR-SERVER-IP:8080/1GB.bin`.

Away from home, use a VPN such as Tailscale, or your own domain. On a public domain, anyone with the address can use your upload, so pick a file name that is hard to guess. The file cannot be behind a login.

## Settings

Your settings and history are in the `.didymus` folder in your home folder.

To carry settings with the program, put `didymus_private.json` beside `didymus.py`. Git ignores it. Both lines are optional:

```json
{
  "homelab": "https://speed.example.com/1GB.bin",
  "servers": "fixed"
}
```

`"servers": "fixed"` always uses the servers in Ashburn, Virginia.

## Commands

```text
python didymus.py --full --no-wait
python didymus.py --path example.com
python didymus.py --add NAS 192.168.1.50
python didymus.py --add Plex 192.168.1.60:32400
python didymus.py --update
python didymus.py --help
```

`--add` adds a device to the network check. `--no-wait` closes the program at the end, for scripts. `--update` only checks. To update, run `git pull` or replace `didymus.py`.

## Data use

A full test uses about 0.6 GB at 100 Mbps, or 6 GB at 1 Gbps. The throttle hunter uses more than one speed test. Nothing downloaded is written to a drive.

## Privacy

No account. Your results stay on your computer. The servers it tests can see your public address, as with any website:

- **Speed:** Cloudflare, DataPacket, Vultr, Hetzner, RackNerd, SpeedyPage, Linux download sites
- **Ping, DNS, time:** Cloudflare, Google, Quad9
- **World ping:** servers in 11 cities, some at Amazon and Microsoft
- **Path owners:** Team Cymru
- **Tamper check:** Mozilla, and three public websites
- **Call test:** Cloudflare, Google
- **Updates:** GitHub, only when you ask
