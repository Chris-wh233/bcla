#!/usr/bin/env python3
"""OpenSSH askpass endpoint; never put a password in argv or protocol output."""

import os

if __name__ == "__main__":
    print(os.environ["BCLA_SSH_SECRET"])
