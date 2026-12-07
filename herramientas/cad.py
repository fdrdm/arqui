#!/usr/bin/env python3
"""Le habla a la ventana abierta de CADCraft (abierta con `cadcraft --control 7979 archivo.dwg`).

    herramientas/cad.py command_line '{"text": "zoom e"}'
    herramientas/cad.py execute '{"command": "line", "params": {"points": [[0,0],[1,0]]}}'
    herramientas/cad.py screenshot '{"path": "/ruta/captura.png"}'

Usa el puente MCP de cadcraft-cli; las herramientas disponibles salen con `cad.py --lista`."""
import json, subprocess, sys

def llamar(pedidos, puerto=7979):
    msgs = [{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "cad.py", "version": "1"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"}] + pedidos
    p = subprocess.Popen(['cadcraft-cli', 'mcp', '--connect', f'127.0.0.1:{puerto}'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    faltan = {m['id'] for m in pedidos}; out = {}
    for m in msgs: p.stdin.write(json.dumps(m) + '\n')
    p.stdin.flush()
    for linea in p.stdout:
        try: d = json.loads(linea)
        except ValueError: continue
        if d.get('id') in faltan:
            out[d['id']] = d; faltan.discard(d['id'])
            if not faltan: break
    p.stdin.close(); p.terminate()
    return out

if __name__ == '__main__':
    if sys.argv[1] == '--lista':
        r = llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}])[1]
        for t in r['result']['tools']: print(t['name'], '-', t['description'].split('\n')[0][:150])
        sys.exit()
    r = llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": sys.argv[1], "arguments": json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}}}])[1]
    if 'error' in r: print('ERROR', r['error']); sys.exit(1)
    for c in r['result'].get('content', []):
        print(c['text'] if c.get('type') == 'text' else f"[{c.get('type')} {len(c.get('data', ''))} bytes]")
    if r['result'].get('isError'): sys.exit(1)
