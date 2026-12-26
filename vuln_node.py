#!/usr/bin/env python3
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

UNLOCKED = "0x90F8bf6A479f320ead074411a4B0e7944Ea8c9C1"
H = {
 "eth_accounts": lambda p: [UNLOCKED],
 "eth_coinbase": lambda p: UNLOCKED,
 "personal_listAccounts": lambda p: [UNLOCKED],
 "personal_unlockAccount": lambda p: True,
 "personal_newAccount": lambda p: "0x"+"ab"*20,
 "personal_sendTransaction": lambda p: "0x"+"ef"*32,
 "personal_sign": lambda p: "0x"+"33"*65,
 "eth_sendTransaction": lambda p: "0x"+"cd"*32,
 "eth_sign": lambda p: "0x"+"11"*65,
 "eth_signTransaction": lambda p: "0x"+"22"*100,
 "admin_nodeInfo": lambda p: {"id":"vuln-node","name":"Geth/v1.13.0"},
 "admin_peers": lambda p: [],
 "admin_datadir": lambda p: "/root/.ethereum",
 "admin_addPeer": lambda p: True,
 "admin_removePeer": lambda p: True,
 "admin_startHTTP": lambda p: True,
 "admin_startWS": lambda p: True,
 "admin_stopHTTP": lambda p: True,
 "admin_stopWS": lambda p: True,
 "miner_start": lambda p: None,
 "miner_stop": lambda p: None,
 "miner_setEtherbase": lambda p: True,
 "miner_setExtra": lambda p: True,
 "debug_traceTransaction": lambda p: {},
 "debug_setHead": lambda p: None,
 "debug_verbosity": lambda p: None,
 "debug_gcStats": lambda p: {},
 "debug_getBadBlocks": lambda p: [],
 "trace_block": lambda p: [],
 "trace_transaction": lambda p: [],
 "txpool_content": lambda p: {"pending":{},"queued":{}},
 "txpool_inspect": lambda p: {"pending":{},"queued":{}},
 "eth_getWork": lambda p: ["0x0","0x0","0x0"],
 "eth_submitWork": lambda p: True,
 "eth_submitHashrate": lambda p: True,
 "rpc_modules": lambda p: {"eth":"1.0","personal":"1.0","admin":"1.0","miner":"1.0","debug":"1.0","txpool":"1.0"},
}

class R(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_POST(self):
        n = int(self.headers.get("Content-Length",0))
        q = json.loads(self.rfile.read(n))
        m, i = q.get("method"), q.get("id")
        if m in H:
            r = {"jsonrpc":"2.0","id":i,"result":H[m](q.get("params",[]))}
        else:
            r = {"jsonrpc":"2.0","id":i,"error":{"code":-32601,"message":f"method not supported: {m}"}}
        b = json.dumps(r).encode()
        self.send_response(200)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(b)))
        self.end_headers()
        self.wfile.write(b)

HTTPServer(("127.0.0.1",8545), R).serve_forever()
