#!/bin/bash
#
# Reset permissions in the deploy directory:
#
#   owner   full access; the app runs as this user
#   group   read-only access to code and git history, but not to secrets
#           or the databases
#   others  only the public static files
#
# Runs as the deploy user; no sudo needed.

DEPLOY_DIR=/home/dndspells/dndspells
DEPLOY_GROUP=dndspells

set -e
cd "${DEPLOY_DIR}"

# Start from a known group.
chgrp -R "${DEPLOY_GROUP}" .

# Owner keeps its access; the group may read; others get nothing.
chmod -R g=rX,o= .

# Secrets and data are owner-only.
chmod -R g= dndspells/localconfig.py
shopt -s nullglob
for f in *.sqlite3 *.sqlite3-journal *.sqlite3-wal *.sqlite3-shm; do
  chmod g= "$f"
done

# Others may pass through the deploy dir (to reach static/) but not list it.
chmod 751 .

# Collected static files are public, and so is public/, the web server's
# (empty) document root.
chmod -R a+rX static public

# Scripts stay executable for the owner.
chmod -R u+x bin
