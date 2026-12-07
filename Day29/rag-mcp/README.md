# Day 29: RAG with the Model Context Protocol (MCP)

This project demonstrates how a Python MCP client can discover and call tools exposed by an MCP server. The filesystem example connects to a read-only server and lists and reads a small sample of computational biology notes. A second example connects to an MCP server over Streamable HTTP.

These are MCP client demonstrations; they do not implement a retrieval-augmented generation pipeline or invoke an LLM.

## What's included

- **Filesystem MCP client** (`src/mcp_filesystem_client.py`)
  - Starts `@modelcontextprotocol/server-filesystem` as a child process over stdio.
  - Restricts the server to `data/mcp_demo` in read-only mode.
  - Lists the directory, reads `biology_notes.txt` through a tool and a resource, and checks for available prompts.
- **Streamable HTTP MCP client** (`src/mcp_http_client.py`)
  - Connects to `http://127.0.0.1:3001/mcp`.
  - Lists available tools and calls `list_allowed_directories`.
  - Requires a compatible HTTP MCP server to be started separately; this project does not start one.

## Requirements

- Python 3.12 or newer
- Node.js and npm for the filesystem stdio example (`npx` downloads the filesystem server package on first run)
- A compatible Streamable HTTP MCP server at `http://127.0.0.1:3001/mcp` for the HTTP client example

## Setup on Windows

Run these commands from the `Day29\rag-mcp` directory:

```powershell
py -3.12 -m venv .venv312
.\.venv312\Scripts\python.exe -m pip install "mcp[cli]>=2,<3"
```

If `.venv312` already exists, skip the virtual-environment creation command. The project's `requirements.txt` contains additional dependencies used elsewhere in the learning workspace; these two client examples require the MCP SDK.

## Run the filesystem example

```powershell
.\.venv312\Scripts\python.exe .\src\mcp_filesystem_client.py
```

The script launches the filesystem server using `cmd /c npx`, so it works from PowerShell without invoking the blocked `npx.ps1` wrapper directly. The server is configured to read only from `data/mcp_demo`.

To start the filesystem server manually from PowerShell instead, use the Windows command wrapper:

```powershell
npx.cmd -y @modelcontextprotocol/server-filesystem --read-only "C:\Users\Priyanka S\Documents\agentic-ai\Day29\rag-mcp\data\mcp_demo"
```

When started manually, the server runs in the foreground and communicates over stdio. The Python client normally starts and stops its own server process; do not start a second server for that run.

## Run the Streamable HTTP example

First start a compatible MCP server configured to listen at `http://127.0.0.1:3001/mcp`. Then, in another PowerShell window:

```powershell
.\.venv312\Scripts\python.exe .\src\mcp_http_client.py
```

The HTTP client expects the server to expose the `list_allowed_directories` tool.

## Sample data

`data/mcp_demo/biology_notes.txt` contains short educational notes about DNA, genes, GC content, FASTQ files, and sequencing quality control. The filesystem server is deliberately limited to this directory in read-only mode.

## Project layout

```text
rag-mcp/
├── data/
│   └── mcp_demo/
│       └── biology_notes.txt
├── src/
│   ├── mcp_filesystem_client.py
│   └── mcp_http_client.py
├── requirements.txt
└── Dockerfile
```