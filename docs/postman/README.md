# Postman

| What | Type | How to use |
| --- | --- | --- |
| PBX MCP Server | MCP request | Create it in Postman with **Part 1** below (it cannot be imported from a file) |
| `webxpay_platform_api.postman_collection.json` | HTTP collection | Import it and follow **Part 2** below |
| `pbx_mcp_server_raw_http.postman_collection.json` | HTTP collection (raw JSON-RPC) | Optional. Only if the MCP request in Part 1 does not work for you |

Never write real keys or passwords in this file or in any other committed file.
Copy them from `.env` in the project root. `.env` is not committed to git.

---

# Part 1. PBX MCP Server

One MCP request. No environment and no variables are needed.

## MCP connection settings

| Field in Postman | Value to type | Where to get it |
| --- | --- | --- |
| Transport | `HTTP` | Always HTTP (not STDIO) |
| URL | `https://hutch.cybergate.lk:9443/ucp/v2/mcp` | The `MCP_SERVER_URL` line in `.env` |
| Header `X-API-Key` | your MCP API key | The `MCP_API_KEY` line in `.env`. Copy only the text after `=`, with no spaces or quotes. To create a new key: open `https://hutch.cybergate.lk/` → **Settings → Account → API Keys** → create a key and copy it |
| Header `call_id` | `postman-test` | Any text you choose. In a real call, the agent sends the call's P-CID (`sip.p_cid`), so the PBX knows which call to transfer or hang up. Postman has no real call, so a test value is fine |

Type the real values. Do not type `{{mcpApiKey}}` or other `{{...}}` names:
those only work with a Postman environment.

## Step 1. Create the MCP request

1. Open Postman and sign in.
2. Click **New** (top left), then choose **MCP**.
3. On the left of the URL box, open the transport dropdown and choose **HTTP**.
4. Paste the URL into the URL box:

   ```
   https://hutch.cybergate.lk:9443/ucp/v2/mcp
   ```

## Step 2. Add the headers

1. Open the **Headers** tab under the URL box.
2. Add two rows:

| Key | Value |
| --- | --- |
| `X-API-Key` | the `MCP_API_KEY` value from `.env` |
| `call_id` | `postman-test` |

You do **not** need to add `Content-Type`, `Accept` or `Mcp-Session-Id`.
Postman adds them itself.

## Step 3. Connect

1. Click **Connect** (right of the URL box).
2. Postman loads the tool list. The server name is `Demo 🚀`.

| Tool | What it does | Arguments | Safe to run? |
| --- | --- | --- | --- |
| `is_office_open` | Checks if the office is open now | none | Yes |
| `lookup_contact` | Finds a contact by phone number in the CRM | `phone_number` | Yes |
| `check_user_availability` | Checks if an extension is available (DND status) | `user_id` | Yes |
| `save_contact` | Creates or updates a CRM contact | `email`, `first_name`, `last_name`, and more | No: writes to the CRM |
| `set_runtime_tier` | Saves the CRM result for the call | `tier` | No: writes to the CRM |
| `transfer_call` | Transfers the live call | `destination number` | **No: acts on a live call** |
| `hangup_call` | Hangs up the live call | `caller_confirmed_no_further_help` | **No: acts on a live call** |

If a tool appears twice, both copies are the same tool. The server lists five
tools twice.

## Step 4. Run a tool

1. In the **Tools** list, click `is_office_open`.
2. Leave the arguments empty and click **Run**.
3. The answer appears in the response panel. On 2026-12-02 it was:

   ```
   Office is closed - no hours configured for today!
   ```

Two more tests that only read data:

| Tool | Argument to enter |
| --- | --- |
| `lookup_contact` | `phone_number` = `0771234567` |
| `check_user_availability` | `user_id` = `923` |

## Step 5. Save the request (optional)

1. Click **Save** (or Ctrl+S / Cmd+S).
2. Name it `PBX MCP Server`.
3. Under **Save to**, click **New Collection**, name it `PBX MCP Server`, and click **Save**.

The API key is saved inside this request. Do not share the request or its
collection with other people.

## Problems and fixes

| What you see | Reason | Fix |
| --- | --- | --- |
| `401` / Unauthorized | Missing or wrong API key | Copy `MCP_API_KEY` from `.env` again, with no spaces before or after |
| "Invalid session ID" | Request sent without a session | Click **Connect** again |
| Timeout / cannot connect | Wrong URL or transport | Choose **HTTP**, and check that the URL has `:9443` and ends with `/ucp/v2/mcp` |
| No **MCP** option under **New** | Old Postman version | Update Postman to the latest version |
| Connect works, but no tools | API key belongs to another account | Create a new key at `https://hutch.cybergate.lk/` → Settings → Account → API Keys |

---

# Part 2. WebxPay Platform API

## Step 1. Import the collection

1. In Postman, click **Import**.
2. Choose `docs/postman/webxpay_platform_api.postman_collection.json`.

## Step 2. Set the collection variables

1. Click the collection **WebxPay Platform API (agent)**, then open the **Variables** tab.
2. Fill in the values:

| Variable | Value | Where to get it |
| --- | --- | --- |
| `baseUrl` | `https://platform-webxpay.cyber.lk` | The `WEBXPAY_API_URL` line in `.env` (already filled in) |
| `email` | `agent@webxpay.lk` | The `WEBXPAY_API_EMAIL` line in `.env` (already filled in) |
| `password` | the agent password | The `WEBXPAY_API_PASSWORD` line in `.env`. It must match `AGENT_PASSWORD` in the platform's own `.env` |
| `token` | leave empty | Filled automatically when you run **Login** |

3. Click **Save**.

## Step 3. Log in and run requests

1. Run **1. Auth › Login**. It saves the token automatically.
2. Run any request in **2. Reads**. The test values are already filled in
   (`WX10231`, `INV-2026-0612`, `TXN78241`, `TXN55190`).

**Careful:** requests in **3. Writes** create real cases, leads, call records
and report requests on the platform. Their text says "POSTMAN TEST", so you
can find and remove them later.
