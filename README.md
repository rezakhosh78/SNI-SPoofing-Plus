# SNI Spoofing Plus

A command-line TCP proxy for Linux and Android with Termux. Choose a destination IPv4 address, a decoy Server Name Indication (SNI), and an optional TLS client profile. Each list has its own timer. You can keep any setting fixed while the others rotate.

[Install](#install) · [First run](#first-run) · [Configuration](#configuration) · [Xray setup](#xray-setup) · [Troubleshooting](#troubleshooting) · [Build and test](main/README.md)

## Install

Use Python 3.10 or later. The Python proxy uses the standard library. The optional uTLS feature requires a separate Xray executable. Use a Linux environment with TCP socket support. Native Windows and macOS are outside the supported platform list.

### Debian or Ubuntu

Install the tools below. If you already have Python and unzip, skip this step.

```sh
sudo apt update
sudo apt install python3 unzip
python3 --version
```

From the directory containing the downloaded archive, run these commands.

```sh
unzip sni-spoofing-plus.zip
cd sni-spoofing-plus/main
```

### Android with Termux

Run the following inside Termux. Grant storage access when prompted. The example assumes the ZIP is in the Android Download folder. Extract it under your Termux home directory so scripts can run there.

```sh
pkg update
pkg install python unzip
termux-setup-storage
cd "$HOME"
unzip "$HOME/storage/downloads/sni-spoofing-plus.zip"
cd sni-spoofing-plus/main
python3 --version
```

### Verify the installation

Run all remaining commands from the **main** directory. If you downloaded a source checkout without the launchers, run `sh build.sh` first.

```sh
chmod +x sni-spoofing-plus sni-spoofing-plus-easy
./sni-spoofing-plus version
./sni-spoofing-plus help
```

The version line starts with **SNI Spoofing Plus**. Local builds may report **dev**. You can also run the launcher through Python, for example `python3 sni-spoofing-plus help`.

## First run

Start with a service you control or have permission to use. Have its IPv4 address, TCP port, and actual TLS hostname ready.

```sh
./sni-spoofing-plus rotate
```

The wizard creates `rotation.json` in your current directory. It asks for three independent settings.

1. **Connect IP** — Enter one or more IPv4 addresses for the same service, separated by commas. All addresses must accept the same destination port.
2. **SNI (decoy)** — Enter hostnames separated by commas. Omit URL schemes, paths, and ports. The default method uses these names for the decoy. Your client must still use the correct TLS hostname for certificate verification.
3. **uTLS** — Press Enter to let your existing client handle TLS. To select browser profiles, follow [Xray setup](#xray-setup) first.

For each list with multiple values, press Enter to rotate or type **n** to keep the first value. Enter a positive whole number of minutes. The default is five minutes.

### Connect your client

| Mode | Local endpoint | Client setup |
|---|---|---|
| External TLS client | 127.0.0.1:18443 | Set the connection address and port to this endpoint. Keep the actual server name and any required HTTP Host header. |
| Xray with uTLS | 127.0.0.1:10808 | Configure your application to use this local SOCKS5 proxy. Xray handles TLS. |

Keep certificate verification enabled. The first endpoint accepts the original TCP stream. Only the second endpoint provides SOCKS5. The proxy runs in the foreground. Stop it with **Ctrl+C**.

### Restart or create a separate profile

Running the same command loads the saved file. To edit a profile, stop the process, edit the JSON, and restart. A new filename opens the wizard again. Put the filename before any options.

```sh
./sni-spoofing-plus rotate rotation.json
```

For a server listening on port 8443 and a local listener on port 19000, use the following command instead. Update your external client to match the local port.

```sh
./sni-spoofing-plus rotate work.json --port 8443 --lport 19000
```

## Configuration

This example illustrates the file format. Replace the documentation addresses and hostnames before running it.

```json
{
  "ip": {"values": ["192.0.2.10", "192.0.2.11"], "enabled": true, "minutes": 10},
  "sni": {"values": ["a.example", "b.example"], "enabled": true, "minutes": 5},
  "utls": null
}
```

| Field | Meaning |
|---|---|
| values | A nonempty ordered list. After the last entry the list starts again. |
| enabled | Set to false to pin the first entry. A single value always stays fixed. |
| minutes | A positive integer for this list only. Required even when the list is fixed. |
| utls | Set to null to run without Xray. A profile object with enabled set to false still uses Xray. |
| outbound | Path to one Xray outbound JSON object, resolved relative to the rotation file. Required with uTLS. |
| socks | Local SOCKS5 port for Xray mode. Choose an unused port distinct from the TCP listener. |

Timers start when the proxy starts. A new connection uses the entry for the current time slot. Existing streams stay open. Restarting resets the timers. The example above produces this sequence.

| Elapsed time | Connect IP | Decoy SNI |
|---|---|---|
| 0 to under 5 minutes | 192.0.2.10 | a.example |
| 5 to under 10 minutes | 192.0.2.10 | b.example |
| 10 to under 15 minutes | 192.0.2.11 | a.example |
| 15 to under 20 minutes | 192.0.2.11 | b.example |

At minute 20 the cycle repeats. By default health checks are off. Without Healthy Connect IP, startup requires a reachable first address. Rotation supports TCP over IPv4. UDP, QUIC, and REALITY are outside this mode.

## Healthy Connect IP and automatic failover

Choose **y** at **Healthy Connect IP only + automatic failover?** or use this one-run switch on an existing profile.

```sh
./sni-spoofing-plus rotate rotation.json --healthy-ip
```

For persistent settings, replace the ip section in your profile with your own addresses following this example.

```json
{
  "ip": {
    "values": ["192.0.2.10", "192.0.2.11"],
    "enabled": true,
    "minutes": 5,
    "healthy_only": true
  }
}
```

Use at least two IPv4 addresses for the same service and port. With healthy_only on, enabled controls scheduled changes. Set enabled to false for failover only. The last successful destination stays preferred until a failure or a scheduled change. To pin one address strictly, turn both options off.

Checks run on new connections. The listener can start even if the first address is down. The proxy tries the selected TCP endpoint with a three-second connect timeout. If that fails before client data is sent, it skips the address for 30 seconds and tries the next candidate for the same request. Expired entries become eligible on a later turn. If all fail, the listener stays up for future requests. Path discovery and TLS verification can add time.

TCP reachability alone cannot confirm TLS or application health. To require a verified SNI path as well, run the following command. An IP with no passing SNI is skipped for that request.

```sh
./sni-spoofing-plus rotate rotation.json --healthy-ip --healthy-sni
```

An established connection cannot move across IPs. After a midstream failure, the client must reconnect. The proxy never replays previously sent data.

## Healthy SNI only

Choose **y** at **Rotate only healthy SNIs?** in the new profile wizard. Enable SNI rotation and list at least two distinct names for fallback. For an existing profile, enable checks for a single run without rewriting the file.

```sh
./sni-spoofing-plus rotate rotation.json --healthy-sni
```

With Xray the real hostname comes from outbound TLS serverName. Otherwise enter the real certificate hostname when prompted. Use one real TLS service per profile. To make checks permanent, edit the sni object inside your existing configuration. Replace the examples with your own hostnames.

```json
{
  "sni": {
    "values": ["a.example", "b.example", "c.example"],
    "enabled": true,
    "minutes": 5,
    "healthy_only": true,
    "check_host": "service.example"
  }
}
```

The proxy checks the chosen decoy through the configured TCP method and destination, using a separate Python TLS handshake with certificate and hostname verification. It sends no account credentials. Results are separate per IP. A pass is cached for 60 seconds. A failure skips that candidate for 30 seconds. A new connection checks expired entries when their turn returns. The first connection or a timeout can delay selection. The HEALTH lines report the result.

If none pass, the new connection closes. Existing streams stay open. When SNI rotation is disabled only the pinned first entry is eligible. A successful check cannot guarantee the next connection or test a specific uTLS fingerprint, transport or login. Supported methods are spoof-sni (default), spoof-sni-record and spoof-ClientHello.

## Xray setup

1. Download a compatible build from [Xray-core releases](https://github.com/XTLS/Xray-core/releases). Check your architecture with `uname -m`. Extract the executable for your platform.
2. If the extracted executable is named `xray` and is in the current directory, use the commands below. If your system already provides Xray, just verify its version.

```sh
mkdir -p "$HOME/.local/bin"
install -m 755 ./xray "$HOME/.local/bin/xray"
export PATH="$HOME/.local/bin:$PATH"
xray version
```

Add the export line to your shell startup file if you want the change to persist. On Android use a compatible Android build.

3. From the project main directory, create a private outbound file on first use. Skip this step if you already have one.

```sh
umask 077
cp -n outbound.example.json outbound.json
chmod 600 outbound.json
```

4. Edit [the example structure](main/outbound.example.json) in your local copy. Supply one VLESS, VMess, or Trojan outbound with one endpoint, valid account details, TLS security, and an explicit `streamSettings.tlsSettings.serverName`. For WebSocket, specify the Host header and path. The program directs the outbound to its local TCP listener and selects the remote IP from the rotation profile. Set the actual remote port with `--port`.
5. Run `./sni-spoofing-plus rotate browser.json`. Choose **y** at the Xray prompt, then enter profile numbers in order, for example **1,2,3**. Accept the default outbound filename and SOCKS port or enter your own.

| Number | Profile | Number | Profile |
|---|---|---|---|
| 1 | Chrome | 4 | iOS |
| 2 | Firefox | 5 | Android |
| 3 | Safari | 6 | Edge |

For a complete file layout see [rotation.example.json](main/rotation.example.json). Its loopback addresses are test fixtures. Replace them before use. Keep credentials and personal configuration files out of version control. The local SOCKS listeners have no password. Use them only on a trusted device.

## Commands

| Command | Purpose |
|---|---|
| `./sni-spoofing-plus rotate` | Create or load the default rotation profile. |
| `./sni-spoofing-plus easy` | Open the separate guided link importer. It saves the last link in your home directory. |
| `./sni-spoofing-plus list` | Show available methods and supported modes. |
| `./sni-spoofing-plus help` | Read the full syntax for proxy, test, check, auto, and hops. |
| `./sni-spoofing-plus version` | Print the build version. |

## Troubleshooting

| Symptom | What to check |
|---|---|
| File missing or permission denied | Confirm you are in main. Build from source if needed. Try launching with python3. |
| Wizard skipped | The profile already exists. Edit it or pass a fresh filename. |
| Connection refused at startup | Verify the first IP and the actual server port. Port 443 is the default. |
| Address already in use | Choose a free local port. Check the SOCKS port and internal Xray ports starting at 29080. |
| Xray missing or exits immediately | Run xray version in the same shell. Check the outbound file path, JSON syntax, and TLS serverName. |
| No visible profile change | Start a new connection after the interval. A client may reuse an existing stream. |
| Certificate mismatch | Verify the real TLS hostname, service address, and transport settings. |
| JSON error | Use double quotes, lowercase true or false, and no trailing commas. |

To validate your file locally, run `python3 -m json.tool rotation.json`. Avoid sharing the output if it contains private information.

## Updates and removal

Extract updates into a fresh directory. Back up your private profile and outbound files before transferring them. Run the [local checks](main/README.md) before starting the new version. To remove the application, stop it and remove its directory after saving any files you need. Easy mode also stores the last imported link at `~/.sni-spoofing-plus-easy-link`. Xray is installed separately.

## License

Distributed under the [MIT License](LICENSE). Based on work by [parsa222](https://github.com/parsa222).
