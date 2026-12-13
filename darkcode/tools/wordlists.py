from __future__ import annotations

DIRS = (
    "admin", "api", "app", "assets", "backup", "backups", "bin", "blog", "cgi-bin",
    "config", "console", "css", "dashboard", "data", "db", "debug", "dev", "docs",
    "download", "env", "files", "fonts", "graphql", "health", "img", "images",
    "include", "internal", "js", "login", "logs", "media", "metrics", "old", "panel",
    "phpinfo.php", "private", "robots.txt", "sitemap.xml", "src", "staging", "static",
    "status", "swagger", "swagger.json", "temp", "test", "tmp", "upload", "uploads",
    "v1", "v2", "vendor", "web.config", ".git/config", ".env", ".well-known/security.txt",
)

SUBDOMAINS = (
    "www", "api", "app", "admin", "dev", "staging", "test", "mail", "webmail", "smtp",
    "pop", "imap", "vpn", "ftp", "ns1", "ns2", "mx", "blog", "shop", "cdn", "static",
    "assets", "img", "media", "db", "sql", "redis", "mongo", "git", "ci", "jenkins",
    "grafana", "kibana", "prometheus", "status", "monitor", "beta", "demo", "portal",
)

PASSWORDS = (
    "password", "123456", "12345678", "qwerty", "admin", "letmein", "welcome",
    "monkey", "dragon", "abc123", "iloveyou", "master", "sunshine", "trustno1",
    "password1", "Password1", "Password123", "admin123", "root", "toor", "changeme",
    "secret", "test", "guest", "default", "Passw0rd!", "P@ssw0rd",
)

TOP_PORTS = (21, 22, 23, 25, 53, 80, 110, 111, 135, 139, 143, 443, 445, 993, 995,
             1433, 1521, 2049, 3000, 3306, 3389, 5000, 5432, 5601, 5900, 6379,
             8000, 8080, 8081, 8443, 8888, 9000, 9090, 9200, 27017)