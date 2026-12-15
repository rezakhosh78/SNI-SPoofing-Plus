# SNI Spoofing Plus — Build and test

For Linux and Termux installation, first-run prompts, client settings, profile examples, and troubleshooting, see the [English user guide](../README.md).

## Build from source

Run these commands from this directory using Python 3.10 or later and a POSIX shell.

```sh
python3 --version
sh build.sh
./sni-spoofing-plus version
./sni-spoofing-plus help
```

The build produces two Python zip applications. The main command is `sni-spoofing-plus`. The standalone `sni-spoofing-plus-easy` launcher opens the link importer. Rebuild both after editing the Python package in [src/sni_spoofing_plus](src/sni_spoofing_plus).

## Local checks

```sh
python3 selftest.py
python3 test_rotation.py
```

The first command checks the CLI, parsing, and local proxy behavior. The second checks timer boundaries and fixed selections. Leave the example files unchanged for these tests.

With Xray available on PATH, run the optional integration check.

```sh
xray version
python3 test_rotation.py --xray
```

This check uses local sockets and example settings to inspect the initial TLS message for each profile. It does not establish a session with a remote service. Stop other instances using port 10808 before running it.

## Start a profile

```sh
./sni-spoofing-plus rotate rotation.json
```

The wizard creates the profile if missing. Use [rotation.example.json](rotation.example.json) and [outbound.example.json](outbound.example.json) as format references. Keep private credentials in separate files. Stop with Ctrl+C.

## Health tests

Run `python3 test_health.py` for fallback, recovery, cache, and concurrency checks. With OpenSSL installed use `python3 test_health.py --tls` to also verify local certificate handling.

## IP failover tests

Run `python3 test_ip.py` to check the timers and exercise the built TCP proxy with loopback servers.
