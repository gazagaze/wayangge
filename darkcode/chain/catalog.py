"""catalog.py - katalog teknik per kategori (ringkas, satu baris per teknik)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Tek:
    nama: str
    kategori: str
    alat: tuple[str, ...] = ()
    butuh: tuple[str, ...] = ()
    hasil: tuple[str, ...] = ()
    bukti: tuple[str, ...] = ()
    dampak: int = 1
    biaya: int = 1
    blackbox: bool = True


def _t(nama, kat, alat="", butuh="", hasil="", bukti="", dampak=1, biaya=1, bb=True):
    f = lambda x: tuple(y for y in x.split(",") if y)  # noqa: E731
    return Tek(nama, kat, f(alat), f(butuh), f(hasil), f(bukti), dampak, biaya, bb)


KATEGORI = {
    "recon": "Reconnaissance",
    "web": "Web Application & OWASP Top 10",
    "auth": "Authentication, Session & Access Control",
    "api": "API, GraphQL & Client-Side Logic",
    "infra": "Network, Wireless & Infrastructure",
    "ad": "Active Directory, Identity & Post-Exploitation",
}

KATALOG: list[Tek] = [
    _t("dns_enum", "recon", "dig,subfinder", "", "host,subdomain", "subdomain", 1, 1),
    _t("port_scan", "recon", "naabu,nmap", "host", "port", "port", 1, 2),
    _t("fingerprint", "recon", "httpx,whatweb", "host", "tech,url", "server", 1, 1),
    _t("crawl", "recon", "katana,gau", "url", "endpoint,param", "endpoint", 1, 2),
    _t("content_discovery", "recon", "ffuf", "url", "endpoint", "non-404", 1, 2),
    _t("js_analysis", "recon", "linkfinder", "endpoint", "endpoint,secret", "endpoint", 1, 2),
    _t("api_docs", "recon", "curl", "url", "endpoint,schema", "api_data", 1, 1),
    _t("tls_info", "recon", "sslyze", "host", "tech", "tls", 1, 1),
    _t("sqli", "web", "sqlmap,xp", "param", "db_dump,creds", "sql", 5, 3),
    _t("xss", "web", "dalfox,kxss", "param", "exec_js", "dialog", 3, 2),
    _t("lfi", "web", "xp", "param", "file_read", "root:x:0", 4, 2),
    _t("rce", "web", "xp,commix", "param", "rce", "uid=", 5, 3),
    _t("xxe", "web", "xp", "param_xml", "file_read", "entity", 4, 2),
    _t("ssti", "web", "xp", "param", "rce", "49", 5, 2),
    _t("ssrf", "web", "xp", "param", "internal_access", "metadata", 4, 3),
    _t("path_traversal", "web", "xp", "param", "file_read", "passwd", 4, 2),
    _t("open_redirect", "web", "xp", "param", "redirect", "location", 2, 1),
    _t("crlf", "web", "xp", "param", "header_inject", "set-cookie", 3, 2),
    _t("host_header", "web", "xp", "url", "cache_poison", "pantul", 3, 2),
    _t("cors", "web", "xp", "url", "cross_origin_read", "access-control", 3, 1),
    _t("security_misconfig", "web", "header_audit", "url", "info", "hilang", 2, 1),
    _t("default_creds", "auth", "hydra,xp", "endpoint_login", "creds", "login", 4, 2),
    _t("bruteforce", "auth", "hydra", "endpoint_login", "creds", "valid", 4, 4),
    _t("user_enum", "auth", "xp", "endpoint_login", "username", "beda", 2, 1),
    _t("auth_bypass", "auth", "xp", "url", "akses_admin", "admin", 5, 3),
    _t("idor", "auth", "xp", "endpoint,creds", "data_lain", "user lain", 4, 2),
    _t("jwt_attacks", "auth", "jwt_tool,xp", "token", "akses_admin,rce", "kid", 5, 3),
    _t("session_flaws", "auth", "xp", "cookie", "session_hijack", "httponly", 3, 2),
    _t("mass_assignment", "auth", "xp", "endpoint", "privilege_escalation", "role", 4, 2),
    _t("force_browsing", "auth", "ffuf", "endpoint", "akses_admin", "200", 3, 1),
    _t("api_discovery", "api", "curl,bx", "url", "endpoint,schema,token", "api_data", 1, 1),
    _t("bola", "api", "xp", "endpoint,creds", "data_lain", "objek lain", 4, 2),
    _t("bopla", "api", "xp", "endpoint,creds", "privilege_escalation", "admin", 4, 2),
    _t("excessive_data", "api", "curl", "endpoint", "data_lain", "field", 2, 1),
    _t("rate_limit", "api", "curl", "endpoint", "info", "tanpa 429", 2, 2),
    _t("graphql_introspect", "api", "curl", "endpoint_graphql", "schema", "__schema", 2, 1),
    _t("graphql_abuse", "api", "curl", "schema", "data_lain", "nested", 3, 2),
    _t("jsonp", "api", "curl", "endpoint", "cross_origin_read", "callback", 3, 1),
    _t("dom_xss", "api", "bx", "endpoint", "exec_js", "dialog", 3, 2),
    _t("postmessage", "api", "bx", "endpoint", "exec_js", "origin", 3, 2),
    _t("cswsh", "api", "bx", "endpoint_ws", "data_lain", "101", 3, 2),
    _t("prototype_pollution", "api", "xp", "param", "exec_js", "__proto__", 3, 2),
    _t("cache_deception", "api", "curl", "url", "cache_poison", "x-cache", 3, 2),
    _t("service_enum", "infra", "nmap", "port", "service", "versi", 1, 2),
    _t("vuln_service", "infra", "nmap,nuclei", "service", "cve", "cve", 4, 3),
    _t("tls_weak", "infra", "testssl_sh,sslyze", "host", "info", "cipher", 2, 1),
    _t("snmp", "infra", "snmpwalk", "port", "info", "community", 3, 2),
    _t("smb_open", "infra", "smbclient,nmap", "port", "share", "share", 4, 2),
    _t("ftp_anon", "infra", "curl", "port", "share", "anonymous", 3, 1),
    _t("db_open", "infra", "nmap", "port", "db_access", "mysql", 5, 2),
    _t("wifi_recon", "infra", "airmon-ng", "", "ssid", "ssid", 1, 2, False),
    _t("wifi_handshake", "infra", "aircrack-ng", "ssid", "handshake", "handshake", 3, 4, False),
    _t("cloud_metadata", "infra", "curl", "internal_access", "creds", "169.254", 5, 2),
    _t("ad_recon", "ad", "nmap,crackmapexec", "port", "domain,user", "domain", 1, 2, False),
    _t("kerbrute_enum", "ad", "kerbrute", "domain", "user", "preauth", 2, 2, False),
    _t("asrep_roast", "ad", "impacket", "user", "hash", "as-rep", 4, 2, False),
    _t("kerberoast", "ad", "impacket", "user", "hash", "tgs", 4, 2, False),
    _t("password_spray", "ad", "crackmapexec", "user", "creds", "valid", 4, 3, False),
    _t("adcs_abuse", "ad", "certipy", "domain,cred", "domain_admin", "sertifikat", 5, 3, False),
    _t("lateral_movement", "ad", "evil-winrm,crackmapexec", "creds", "shell", "eksekusi", 5, 4, False),
    _t("privilege_escalation", "ad", "linpeas,winpeas", "shell", "root_shell", "uid=0", 5, 3, False),
    _t("persistence", "ad", "", "root_shell", "implant", "persist", 5, 3, False),
    _t("cred_dump", "ad", "mimikatz,secretsdump", "root_shell", "hash,creds", "hash", 5, 3, False),
    # --- teknik dari outcomes (taksonomi mlbridge/_ALIAS) ---
    _t("param", "recon", "arjun_params,http_methods", "url", "param", "param", 1, 1),
    _t("api", "api", "arjun_params,http_methods", "url", "endpoint", "api", 1, 1),
    _t("swagger", "api", "dir_bruteforce", "url", "endpoint,schema", "swagger", 1, 1),
    _t("method", "web", "http_methods", "url", "info", "allow", 2, 1),
    _t("nosql", "web", "nuclei_scan", "param", "db_dump", "nosql", 4, 2),
    _t("secret", "recon", "trufflehog_scan,gitleaks_scan", "endpoint", "secret", "secret", 3, 2),
    _t("fuzz", "recon", "dir_bruteforce,arjun_params", "url", "endpoint", "non-404", 1, 2),
    _t("graphql", "api", "nuclei_scan,arjun_params", "endpoint", "schema", "graphql", 2, 1),
    _t("git", "recon", "dir_bruteforce", "url", "secret", ".git", 3, 1),
    _t("upload", "web", "nuclei_scan", "endpoint", "rce", "upload", 4, 2),
    _t("jwtattack", "auth", "jwt_tool_run,jwt_forge,jwt_decode", "token", "akses_admin", "jwt", 5, 3),
    _t("token", "auth", "jwt_decode,jwt_forge", "endpoint", "token", "token", 2, 1),
    _t("env", "recon", "dir_bruteforce,trufflehog_scan", "url", "secret", ".env", 3, 1),
    _t("csrf", "web", "xsrfprobe_scan", "endpoint", "csrf", "csrf", 3, 2),
    _t("blob", "api", "dir_bruteforce,http_methods", "url", "data_lain", "blob", 3, 1),
    _t("redirect", "web", "http_methods,nuclei_scan", "param", "redirect", "location", 2, 1),
    _t("waf", "recon", "header_audit", "url", "info", "waf", 1, 1),
    _t("hostheader", "web", "header_audit,http_methods", "url", "cache_poison", "host", 3, 2),
    _t("cache", "web", "header_audit,http_methods", "url", "cache_poison", "cache", 3, 2),
    _t("takeover", "recon", "dnsx_resolve,subfinder_enum", "host", "takeover", "takeover", 4, 2),
    _t("backup", "recon", "dir_bruteforce", "url", "secret", "backup", 3, 1),
    _t("xssinject", "web", "xsstrike_scan,dalfox_xss", "param", "exec_js", "xss", 3, 2),
]

KATALOG_BY_NAMA = {t.nama: t for t in KATALOG}
