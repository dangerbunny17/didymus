# THIRD SEAL

A full network test for the terminal. One Python file, no packages to install, no ads, no verdicts. It shows numbers.

```text
        ________  __________  ____     _____ _________    __
       /_  __/ / / /  _/ __ \/ __ \   / ___// ____/   |  / /
        / / / /_/ // // /_/ / / / /   \__ \/ __/ / /| | / /
       / / / __  // // _, _/ /_/ /   ___/ / /___/ ___ |/ /___
      /_/ /_/ /_/___/_/ |_/_____/   /____/_____/_/  |_/_____/

      I looked, and there before me was a black horse!
      Revelation 6:5
```

> This project was vibecoded — built with Claude (Anthropic) as the implementation engine.
> The product vision, design, and workflow logic are human; the code is AI-assisted.

## Why

Internet providers know the addresses of the popular speed tests, and can treat that traffic differently. THIRD SEAL does not use Ookla or Netflix servers. It downloads from several hosting companies near you, and also from an ordinary public download site. You can add your own server too.

## Run it

You need Python 3.8 or later. It is written for Windows, Linux and macOS.

```text
git clone https://github.com/dangerbunny17/thirdseal.git
cd thirdseal
python thirdseal.py
```

You can also download only `thirdseal.py` and run it. On Linux and macOS, the command can be `python3`.

Use a full-screen window. At 156 columns by 30 lines or larger, the full test is one dashboard. In a smaller window, the results are a list.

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

If a server fails, the next closest takes its place. The list has about 100 servers in 61 cities. The choice is saved for 30 days, and it is made again if you move. To do it again now, use **Settings > Speed servers**. To keep the same servers, use **Settings > Lock servers**.

Some places are far from a server on the list, for example Perth, Alaska, Central Asia and parts of Africa.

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

### 4. Tell THIRD SEAL

Open **Settings > Homelab file** and paste the address. The program checks that it works. Or use the command:

```text
python thirdseal.py --homelab https://speed.example.com/1GB.bin
```

### Add devices

The network check can also ping your devices, or check that a port is open. Use **Settings > Add a device**, or:

```text
python thirdseal.py --add NAS 192.168.1.50
python thirdseal.py --add Plex 192.168.1.60:32400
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

Settings are saved in the `.thirdseal` folder in your home folder. They are not in this folder, so they do not go to GitHub.

### Optional private file

To carry your settings with the program, put a file named `thirdseal_private.json` beside `thirdseal.py`:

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
python thirdseal.py --full --no-wait
python thirdseal.py --path example.com
python thirdseal.py --help
```

## Data use

Test downloads stay in memory and are then discarded. They are not written to a drive.

A speed test uses as much data as your connection can move in that time. At 100 Mbps, a full test uses about 0.6 GB. At 1 Gbps, about 6 GB. The throttle hunter uses more than one speed test. Be careful on a mobile data plan.

## Privacy

There is no account, and the program does not send your results anywhere. Results stay in the `.thirdseal` folder. To remove everything, delete that folder and the program.

The tests must contact other servers, and those servers see your public address, as with any website:

- **Speed:** Cloudflare, DataPacket, Vultr, Hetzner, RackNerd, SpeedyPage, and Linux download sites
- **Ping, DNS and time:** Cloudflare, Google and Quad9
- **World ping:** servers in 11 cities, some at Amazon and Microsoft
- **Path owners:** Team Cymru
- **Tamper check:** Mozilla, and the certificates of three public websites
- **Call test:** Cloudflare and Google
