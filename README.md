<img src="assets/icon.svg" width="96" alt="A carpenter's square and a spear">

# DIDYMUS

A full network test for the terminal. One Python file, no packages to install, no ads.

```text
      ██████  ██ ██████  ██    ██ ███    ███ ██    ██ ███████
      ██   ██ ██ ██   ██  ██  ██  ████  ████ ██    ██ ██
      ██   ██ ██ ██   ██   ████   ██ ████ ██ ██    ██ ███████
      ██   ██ ██ ██   ██    ██    ██  ██  ██ ██    ██      ██
      ██████  ██ ██████     ██    ██      ██  ██████  ███████

      "Unless I see the nail marks... I will not believe."
      John 20:25
```

Didymus is the other name of the apostle Thomas, who did not believe it until he saw it himself. The logo is his traditional symbol, a carpenter's square and a spear. Before version 4.0, this program was THIRD SEAL.

> This project was vibecoded — built with Claude (Anthropic) as the implementation engine.
> The product vision, design, and workflow logic are human; the code is AI-assisted.

## Why

Internet providers know the addresses of the popular speed tests, and can treat that traffic differently. DIDYMUS does not use Ookla or Netflix servers. It downloads from several hosting companies near you, and also from an ordinary public download site. You can add your own server too.

## Run it

You need Python 3.8 or later. It is written for Windows, Linux and macOS.

```text
git clone https://github.com/dangerbunny17/didymus.git
cd didymus
python didymus.py
```

You can also download only `didymus.py` and run it. On Linux and macOS, the command can be `python3`.

The results are in boxes. In a window of 166 columns by 42 lines or larger, the full test fits on one screen. In a smaller window, the boxes are below each other, and the window follows the current test. To see other boxes while a test runs, use the arrow keys, PgUp, PgDn, Home or the mouse wheel. End goes back to the current test. If you change the window size during or after a test, the boxes are drawn again to fit. Below 65 columns or 15 lines, the results are a plain list. Colors separate the numbers (blue = download, purple = upload). The dot beside a verdict is green, orange or red. To turn colors off, set `NO_COLOR=1`.

## The menu

Use the arrow keys and Enter, or press the key.

| Key | Test | Time | What it measures |
|---|---|---|---|
| 1 | Full test | 2 min | Network, speed, path, world ping, tamper and call tests |
| 2 | Quick test | 25 s | Network check and one short speed test |
| 3 | Network check | 15 s | Adapter, Wi-Fi, DNS, clock and ping |
| 4 | Speed test | 80 s | Download, upload, and delay under load |
| 5 | Live ping | no limit | A graph that records the time of each drop |
| 6 | Throttle hunter | 90 s | Does the speed fall in a long download? |
| 7 | Path | 15 s | Each stop on the way to an address, and who owns it |
| 8 | World ping | 10 s | Delay to 11 cities |
| 9 | Tamper check | 5 s | Does this network change your DNS or web traffic? |
| 0 | Call test | 12 s | Lost and late packets in a voice call |
| H | History | | Averages of your last 30 tests |
| S | Settings | | Your homelab, devices, servers and test length |

At the end of a test: **R** = run again, **M** = menu, **X** = close.

## How it finds servers near you

1. It asks Cloudflare for your country. No GPS, and no exact address.
2. It measures the delay to all the servers in your part of the world, at the same time.
3. It uses the two closest, from different companies if possible, and Cloudflare's closest site.

DataPacket is used only if it is much closer than the others, because it measured slow (24 Mbps on a 300 Mbps connection).

If a server fails, the next closest takes its place. The list has about 100 servers in 61 cities. The choice is saved for 30 days, and it is made again if you move. To do it again now, use **Settings > Speed servers**. To keep the same servers, use **Settings > Lock servers**.

Some places are far from a server on the list, for example Perth, Alaska, Central Asia and parts of Africa.

## Verdicts

Some tests end with a verdict. It uses fixed limits and only the current run. It never uses past results, because a laptop moves to different networks. The speed test gives only numbers.

| Test | Green | Orange | Red |
|---|---|---|---|
| Ping | No loss, or loss at one server only | | Loss at more than one server. It says if the loss starts before or after the router |
| Delay under load | Rises less than 30 ms | 30 to 99 ms | 100 ms or more |
| Call test | Up to 1 % lost or late, 30 ms jitter, 300 ms delay | More than that | More than 5 %, 60 ms or 800 ms |
| Tamper check | No sign | No sign, but some checks got no reply | One or more signs, with the reason |
| Throttle hunter | The speed fell less than 20 % | 20 to 49 % | 50 % or more |

A verdict is a strong hint, not proof. For example, a busy network can look like throttling.

## Add your homelab

A test file on your own server shows the speed between that server and the computer you are using:

- **At home**, it measures your local network.
- **Away from home**, it measures your home upload speed.

The homelab result has its own line. It is not part of the average.

### 1. Make a test file

Put it in a folder that contains nothing else. This makes a 1 GB file:

```text
python -c "import os; f=open('1GB.bin','wb'); [f.write(os.urandom(1000000)) for _ in range(1000)]; f.close()"
```

### 2. Share the folder

**Python** is the fastest to set up. Run this in the folder:

```text
python -m http.server 8080
```

The address is `http://YOUR-SERVER-IP:8080/1GB.bin`. This is a simple server for your own network. Do not open it to the internet.

**Docker** is good for a NAS or a server that is always on:

```text
docker run -d --name speedfile --restart unless-stopped -p 8080:80 -v /path/to/folder:/usr/share/nginx/html:ro nginx:alpine
```

The address is `http://YOUR-SERVER-IP:8080/1GB.bin`.

**Caddy**, if you already have it with your own domain:

```text
speed.example.com {
    root * /path/to/folder
    file_server
}
```

The address is `https://speed.example.com/1GB.bin`.

### 3. Reach it away from home

- **VPN** (Tailscale, WireGuard): use the server's VPN address. Nothing is open to the internet. The result includes the VPN.
- **Your own domain** (Caddy, nginx, Nginx Proxy Manager): the file is public. Anyone who has the address can download it and use your upload. Use a file name that is hard to guess.

The program does not send a user name or password, so the file cannot be behind a login page.

### 4. Tell DIDYMUS

Open **Settings > Homelab file** and paste the address. The program checks that it works. Or use the command:

```text
python didymus.py --homelab https://speed.example.com/1GB.bin
```

### Add devices

The network check can also ping your devices, or check that a port is open. Use **Settings > Add a device**, or:

```text
python didymus.py --add NAS 192.168.1.50
python didymus.py --add Plex 192.168.1.60:32400
```

## Settings

| Setting | What it does |
|---|---|
| Homelab file | Your own test file |
| Add a device, Remove a device | Devices for the network check |
| Speed servers | Finds the closest servers again |
| Lock servers | Keeps the same servers, also if you move |
| Seconds per test | 3 to 60. Normal: 8 |
| Connections | 1 to 32 at the same time. Normal: 6 |
| Check for updates | Compares your version with the one on GitHub |

Settings are saved in the `.didymus` folder in your home folder. They are not in this folder, so they do not go to GitHub.

### Optional private file

To carry your settings with the program, put a file named `didymus_private.json` beside `didymus.py`:

```json
{
  "homelab": "https://speed.example.com/1GB.bin",
  "servers": "fixed"
}
```

`"servers": "fixed"` uses the fixed servers in the code (Ashburn, Virginia) and does not look for closer ones. You can leave out either line. `.gitignore` keeps this file out of Git.

## Commands

Each test also has a command, for scripts and scheduled tasks. Add `--no-wait` to stop the program at the end.

```text
python didymus.py --full --no-wait
python didymus.py --path example.com
python didymus.py --help
```

## Updates

There is no installer. To update, replace `didymus.py`, or run `git pull` in the folder. Your settings and history stay.

If you used THIRD SEAL: the first start of DIDYMUS moves your settings and history from the `.thirdseal` folder to `.didymus`. A `thirdseal_private.json` file still works, and `python thirdseal.py` starts DIDYMUS.

To check for a new version, use **Settings > Check for updates**, or `python didymus.py --update`. The program does not check by itself, and it does not change its own file.

## Data use

Test downloads stay in memory and are then discarded. They are not written to a drive.

A speed test uses as much data as your connection can move in that time. At 100 Mbps, a full test uses about 0.6 GB. At 1 Gbps, about 6 GB. The throttle hunter uses more than one speed test. Be careful on a mobile data plan.

## Privacy

There is no account, and the program does not send your results anywhere. Results stay in the `.didymus` folder. To remove everything, delete that folder and the program.

The tests must contact other servers, and those servers see your public address, as with any website:

- **Speed:** Cloudflare, DataPacket, Vultr, Hetzner, RackNerd, SpeedyPage, and Linux download sites
- **Ping, DNS and time:** Cloudflare, Google and Quad9
- **World ping:** servers in 11 cities, some at Amazon and Microsoft
- **Path owners:** Team Cymru
- **Tamper check:** Mozilla, and the certificates of three public websites
- **Call test:** Cloudflare and Google
- **Check for updates:** GitHub, only when you ask
