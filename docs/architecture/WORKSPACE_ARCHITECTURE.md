# Workspace architecture

[Guide](../README.md) · [Glossary](GLOSSARY.md) · [API](API_CONTRACT.md) · [Security](SECURITY_THREAT_MODEL.md)

## 1. What survives a shutdown?

The **attempt** keeps progress, version and hint usage in PostgreSQL. The **workspace** record identifies the environment assigned to that attempt. A **container** runs only while needed. Monaco and the terminal both work on its `/workspace` files.

![Workspace and submission copies on independent retention timelines](../assets/diagrams/snapshot-timeline.svg)

The two archives have different jobs. Submitting captures one copy for grading while editing continues. Stopping saves a separate copy for recovery. A later submission cannot extend a recovery deadline. Neither archive includes the contents of an unsaved browser tab.

## 2. Select a lab and create its environment

```mermaid
flowchart TD
    Open["Start Lab or Resume"] --> Gate{"Verified owner and published lab?"}
    Gate -->|No| Reject["Reject request"]
    Gate -->|Yes| Lock["Serialize opens for this user"]
    Lock --> Same{"Already running this lab?"}
    Same -->|Yes| Return["Return existing workspace"]
    Same -->|No| Other["Save and remove previous runtime if any"]
    Other -->|Cannot confirm stop| Wait["Keep slot reserved and report issue"]
    Other -->|Slot free| Pick{"Usable attempt?"}
    Pick -->|In progress or retained practice| Pin["Keep pinned version and hints"]
    Pick -->|First visit| New["Create attempt on published version"]
    Pin --> Reserve["Reserve workspace in creating state"]
    New --> Reserve
```

Django checks the session, CSRF, published content and throttle on `POST /api/v1/labs/{slug}/open`. The short Redis lock `lock:user_ws:{user_id}` reduces duplicate work. A PostgreSQL constraint reserves one active row per learner. A completed attempt can resume for practice while retained. Never silently replace an expired or damaged in-progress copy with starter files.

### Provisioning with Docker and gVisor

```mermaid
sequenceDiagram
    participant D as Django manager
    participant A as Host agent
    participant S as Private storage
    participant R as Runtime adapter
    D->>A: Workspace ID, pinned image, limits and short links
    A->>S: Fetch starter and public tests or saved copy
    S-->>A: Archive bytes
    A->>A: Verify identity, size, paths and checksum
    A->>R: Prepare bounded writable workspace
    R->>R: Apply non-root, filesystem and network policy
    R-->>A: Container identity and lab port
    A->>A: Populate files and check shell readiness
    A-->>D: Ready or cleanup failure
    D->>D: Confirm matching reservation and record status
```

Django selects a healthy host with room for this workload. The agent uses five-minute object links outside the learner container. Hardened Docker is for local testing. Production uses Docker with gVisor `runsc`. Prebuilt dependencies live outside the writable project so mounting files does not hide them. A working shell and readable tree mean the IDE is ready. The learner's web server may still be stopped.

### Lifecycle and failures

```mermaid
stateDiagram-v2
    [*] --> creating
    creating --> running : shell and files ready
    creating --> error : failed and runtime removed
    error --> creating : retry after reconciliation
    running --> stopping : idle, switch or stop
    stopping --> stopped : archive verified and runtime removed
    stopping --> running : save failed and runtime intact
    stopped --> creating : valid recovery copy
    stopped --> expired : retention elapsed
    running --> destroyed : confirmed reset or admin termination
    stopped --> destroyed : confirmed reset
```

`creating`, `running` and `stopping` reserve the learner's slot. A timeout does not prove that a container vanished. Ask the agent to reconcile by workspace and container identity before retrying. Never release the slot on an ambiguous response. A delayed operation for an old container must not stop its replacement.

Return 200 for an already running workspace or 201 when ready after start/restore. Return 503 when no host has capacity. A switch includes the old save and stop, so measure it separately from a warm start.

## 3. Read, edit and save

```mermaid
sequenceDiagram
    participant M as Monaco
    participant D as Django
    participant A as Host agent
    M->>D: GET files and files/content with path
    D->>A: Read inside owned running workspace
    A-->>M: Via Django, UTF-8 text and checksum
    M->>M: Keep local buffer dirty until saved
    M->>D: PUT files/content with path, text and CSRF
    D->>A: Validate target and replace file atomically
    alt Write confirmed
        A-->>M: Via Django, checksum and saved time
    else Error or workspace stopped
        A-->>M: Via Django, show failure and retain buffer
    end
```

After roughly 1.5 seconds without typing, or on Ctrl/Cmd+S, save the current revision. Order writes per file. Only clear the dirty flag if the acknowledged revision is still current. Before Submit, Stop or Switch, flush pending changes and wait for success. Refresh the tree on focus or explicit reload after shell commands. File creation, rename and deletion use the same [file API](API_CONTRACT.md).

**Two writers.** A terminal command might replace `posts/views.py` while a browser tab has an old copy. A single filesystem avoids a second copy in PostgreSQL, yet writes can still collide. Compare checksums and offer reload or comparison. A conditional save is a [proposed API extension](API_CONTRACT.md).

**File safety.** Accept bounded relative paths and UTF-8 edits up to 1 MB. Reject traversal, null bytes, unexpected types and escaping links. A separate `realpath` check can become stale before the open. Resolve relative to a trusted directory descriptor and enforce containment during the operation, including both rename parents. The [Linux openat2 documentation](https://man7.org/linux/man-pages/man2/openat2.2.html) describes resolution controls. Apply equivalent protections to mentor reads and archives.

## 4. Terminal and application execution

```mermaid
sequenceDiagram
    participant X as xterm.js
    participant D as Django and Channels
    participant R as Redis
    participant A as Agent PTY
    X->>D: POST ws-token with terminal scope and W1
    D->>R: Store session, owner, scope and ID for 30s
    D-->>X: Opaque ticket
    X->>D: WSS terminal upgrade with ticket
    D->>R: Consume once using GETDEL
    D->>D: Match origin, session, W1 and running status
    D->>A: Attach shell inside W1
    X->>D: Keystrokes and window size
    D->>A: stdin and resize
    A-->>D: Bounded output or exit
    D-->>X: Render terminal response
```

xterm.js draws characters. The shell runs on the workspace host inside the sandbox. Enforce two PTYs per user, 16 KB incoming frames and 256 KB/s output with bounded buffering. Reconnect using a fresh ticket. Stop, reset, logout and revocation must invalidate access, including open streams.

```mermaid
flowchart LR
    Shell["Terminal command"] --> Process["Lab process in W1"]
    Button["Run App"] --> Agent["Agent uses pinned start command"]
    Agent --> Process
    Process --> Ready{"Listening on expected port?"}
    Ready -->|Yes| Preview["Serve preview"]
    Ready -->|No| Log["Show startup error or wait"]
```

Use `npm run dev` for a configured Vite lab or `python manage.py runserver 0.0.0.0:8000` for Django. The listener must be reachable through the agent's private route. A 202 from Run App means the command was accepted. Check readiness on the pinned port (5173 or 8000), report startup errors and avoid launching a second server on the same port. Terminal public tests are local feedback only.

## 5. Live preview and recovery

```mermaid
sequenceDiagram
    participant B as IDE and iframe
    participant C as Caddy
    participant D as Django
    participant A as Agent and lab
    B->>D: POST preview-session with CSRF
    D-->>B: Short-lived bootstrap URL for one host
    B->>C: GET reserved bootstrap path
    C->>D: Validate grant for this preview host
    D-->>B: Via Caddy, host-only preview cookie and redirect
    B->>C: GET page, assets or HMR upgrade
    C->>D: Internal preview-auth with host and cookie
    alt Owner, session and runtime valid
        D-->>C: Trusted agent route and port
        C->>A: Forward without platform credentials
        A-->>B: Via Caddy, application response
    else Invalid
        C-->>B: Deny access
    end
```

An origin such as `https://pv-9f2a.preview.devlaunch.dev` gives the lab root paths like `/dashboard` and keeps it away from the app origin. Use a random DNS-safe label. Configure exact allowed hosts, Django origins and Vite HMR over WSS. A host label is public routing information. The [threat model](SECURITY_THREAT_MODEL.md) explains why sibling domains still require cookie defenses.

### Alex returns two days later

```mermaid
sequenceDiagram
    participant D as Django
    participant A as Agent
    participant S as Storage
    D->>A: Stop W1 after inactivity
    A->>A: Quiesce writes and capture consistent files
    A->>S: Upload new recovery object
    S-->>A: Confirm stored object
    A-->>D: Key, checksum and size
    D->>D: Persist verified recovery pointer
    D->>A: Remove old runtime and confirm
    D->>D: Mark stopped with expiry
    D->>A: Resume A1 with pinned image and fresh URL
    A->>S: Read unexpired object
    A->>A: Verify and extract safely to clean workspace
    A-->>D: Replacement runtime ready
```

Alex used two hints and saved `posts/views.py`. After 20 idle minutes the control worker saves W1. Two days later Alex opens the same lab. Django reads A1's version and **two used hints** from PostgreSQL. The agent restores the files. Alex restarts the server and reconnects the terminal. The running process, socket tickets and RAM were never archived.

- **Activity.** Report recent interaction at most once per 60 seconds. Combine browser activity, successful saves and debounced terminal input. A passive tab, socket ping or continuous process output cannot keep a workspace alive indefinitely. Beat schedules checks every minute. Recheck activity before stopping.
- **Archive.** Use `.tar.zst`. Exclude `node_modules/`, `.venv/`, `__pycache__/`, `.pytest_cache/`, `.vite/`, `dist/` and `.git/` by server policy. Apply the 2,500-file, 25 MB compressed and 512 MB workspace limits during capture and extraction. Reject links, special files, duplicate or escaping paths and excessive expanded bytes. A learner-controlled ignore file cannot relax limits.
- **Consistent capture.** Coordinate shell writers too. For SQLite, use a consistent backup or close writers cleanly before excluding journals. Blindly dropping `*.sqlite3-journal` or WAL files can lose updates. See [SQLite backup](https://www.sqlite.org/backup.html). Future `django_postgres` sidecars would need separate backup rules.
- **Failure.** If capture fails, keep the last good pointer, retain recoverable live files and surface a retry or size warning. Block destructive switching until resolved. For a submission, resume editing after capture and reject oversized work with 413. Reconcile orphaned uploads and bound recovery retries.
- **Expiry and reset.** Check expiry on access even before nightly deletion. Explain a missing or expired copy before asking for a reset. With confirmation, retire the old runtime and its recovery copy, abandon in-progress work and start a new attempt with zero hints used. Preserve completed history, submission copies and XP. Limit resets to five per hour and fifteen per day.

## 6. Container Limits (Stopping Abuse & Fork Bombs)

| Limit | React & Django Containers | Why It Matters (Plain English) |
|---|---|---|
| **CPU** | `1.0` CPU quota | One user compiling code or running a loop can't freeze other users. |
| **Memory (RAM)** | `768 MB` hard limit (swap off) | Stops memory leaks from crashing the Workspace VM. |
| **Max Processes (PIDs)** | `128` processes | Limits the number of processes one program can spawn. |
| **Writable Disk** | `512 MB` `/workspace` + `128 MB` `/tmp` | Stops learners from filling the server's hard drive. |
| **System Files** | Read-only OS root (`--read-only`) | Learners can't tamper with system tools or `/usr/bin`. |
| **User Privileges** | Non-root UID (`10001`), all Linux capabilities dropped | Runs with minimal permissions inside **gVisor (`runsc`)**. |
| **Internet Access** | **Blocked completely** (inbound proxy only) | Restricts outbound abuse. CPU limits still matter. |
| **Sleep / Retention** | **20 min** idle sleep · **14 day** S3 backup | Saves cloud costs while keeping learner progress safe for 2 weeks. |

---

## 7. Items to Verify in Phase 4

1. **gVisor File Watching (`inotify`)**: Test Vite hot-reload responsiveness inside `runsc` during Phase 4; enable lightweight polling (`usePolling: true, interval: 250`) in the Vite config only if `runsc` drops filesystem events.
2. **Portable Disk Quota Driver**: Confirm whether the chosen Linux VM host uses `ext4` project quotas or bounded loopback images for the 512 MB `/workspace` cap.
