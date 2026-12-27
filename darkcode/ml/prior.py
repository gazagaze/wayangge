"""Prior statis per kelas target. Anchor Beta, bukan penimpa."""
PRIOR = {
 "lamp": {"sqli": (4, 1), "xss": (4, 1), "xssinject": (4, 1), "lfi": (3, 1), "upload": (3, 1),
          "csrf": (2, 1), "param": (2, 1), "fuzz": (2, 1), "rce": (2, 2), "swagger": (1, 2),
          "secret": (1, 2), "ssti": (3, 1), "xxe": (3, 1), "crlf": (2, 1), "race": (2, 1),
          "deser": (2, 2)},
 "iis": {"method": (3, 1), "param": (3, 1), "sqli": (2, 1), "xssinject": (2, 1),
         "swagger": (2, 1), "api": (2, 1), "secret": (1, 2), "takeover": (1, 2),
         "xxe": (2, 1), "deser": (2, 1), "crlf": (2, 1)},
 "idp": {"api": (3, 1), "token": (3, 1), "jwtattack": (4, 1), "redirect": (3, 1),
         "param": (2, 1), "hostheader": (1, 2), "cors": (1, 2), "oauth": (3, 1)},
 "cms": {"swagger": (3, 1), "param": (3, 1), "secret": (2, 1), "fuzz": (2, 1),
         "xssinject": (2, 1), "git": (1, 2), "sqli": (1, 2), "upload": (2, 1)},
 "atlassian": {"swagger": (3, 1), "api": (3, 1), "secret": (2, 1), "param": (1, 2),
               "cors": (1, 2), "ssrf": (2, 1)},
 "spa": {"api": (3, 1), "graphql": (3, 1), "param": (3, 1), "nosql": (2, 1),
         "token": (2, 1), "jwtattack": (2, 1), "proto": (3, 1), "massassign": (3, 1),
         "idor": (3, 1)},
 "graphql": {"graphql": (5, 1), "api": (2, 1), "param": (2, 1), "nosql": (2, 1), "ssrf": (2, 1)},
 "storage": {"blob": (5, 1), "api": (1, 2), "secret": (1, 2)},
 "wafed": {"waf": (3, 1), "cache": (3, 1), "hostheader": (2, 1), "method": (2, 1),
           "param": (2, 1), "crlf": (2, 1), "smuggle": (3, 1), "proto": (2, 1)},
 "paramnum": {"sqli": (4, 1), "nosql": (3, 1), "param": (2, 1), "ssrf": (2, 1), "idor": (2, 1)},
 "api": {"idor": (6, 1), "massassign": (5, 1), "nosql": (4, 1), "graphql": (4, 1),
         "jwtattack": (3, 1), "param": (2, 1)},
 "unknown": {"idor": (4, 1), "param": (3, 1), "nosql": (3, 1), "graphql": (3, 1),
             "massassign": (3, 1), "sqli": (3, 1), "ssrf": (2, 1), "jwtattack": (2, 1),
             "oauth": (2, 1), "token": (2, 1), "rce": (2, 2), "ssti": (2, 1),
             "xxe": (2, 1), "smuggle": (1, 2), "git": (2, 1), "env": (2, 1),
             "cors": (2, 1), "fuzz": (2, 1), "swagger": (2, 1), "method": (2, 1),
             "lfi": (3, 1), "listing": (2, 1), "backup": (2, 1)},
}

# --- anchor tambahan, ditambahkan setelah PRIOR utama ---
PRIOR["idp"].update({"oauth": (4, 1), "saml": (3, 1), "resetpoison": (3, 1),
                     "sessionfix": (2, 1), "otp": (2, 1)})
PRIOR["cms"].update({"wp": (3, 1), "ci": (2, 1)})
PRIOR["lamp"].update({"hpp": (2, 1), "csv": (2, 1), "smuggle": (2, 1)})
PRIOR["wafed"].update({"smuggle": (3, 1), "cache": (3, 1), "hpp": (2, 1)})
PRIOR["api"].update({"massassign": (5, 1)})
PRIOR["chain"] = {"rpc_methods": (5, 1), "rpc_admin": (5, 1), "rpc_leak": (4, 1),
                  "rpc_cors": (3, 1), "rpc_batch": (3, 1), "rpc_ratelimit": (2, 1)}
PRIOR["unknown"].update({"race": (2, 1), "proto": (2, 1), "websocket": (2, 1),
                         "actuator": (2, 1), "log4shell": (2, 1), "ldap": (2, 1),
                         "xpath": (2, 1), "deser": (2, 1)})
