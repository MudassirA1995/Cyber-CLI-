import os
import random
import hashlib
from datetime import datetime, timedelta
import pandas as pd

# Configuration
NUM_ROWS = 10000  # Minimum 2,000+ rows
OUTPUT_DIR = os.path.join(os.getcwd(), "data")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "scm_siem_logs_dataset.csv")

# Entity Pools
INTERNAL_IPS = [f"10.{random.randint(0, 10)}.{random.randint(1, 20)}.{random.randint(10, 250)}" for _ in range(60)]
EXTERNAL_IPS = [f"{random.choice([45, 91, 103, 185, 198, 203])}.{random.randint(1, 254)}.{random.randint(1, 254)}.{random.randint(1, 254)}" for _ in range(80)]
USERS = ["admin", "root", "svc_erp", "svc_backup", "jdoe", "m.ali", "netops", "sec_audit", "db_admin", "SYSTEM", "guest", "www-data"]
HOSTS = [
    "FW-EDGE-01", "FW-CORE-02", "ERP-APP-01", "ERP-DB-01", "DC-MAIN-01",
    "WEB-DMZ-01", "WEB-DMZ-02", "SCM-NODE-04", "K8S-WORKER-03", "MAIL-GW-01"
]
LINUX_FILES = ["/etc/ssh/sshd_config", "/etc/sudoers", "/etc/passwd", "/etc/nginx/nginx.conf", "/etc/crontab", "/var/www/html/config.php"]
WIN_FILES = [
    "C:\\Windows\\System32\\drivers\\etc\\hosts",
    "C:\\ProgramData\\Firewall\\policy.xml",
    "HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run"
]
ENDPOINTS = ["/api/v1/login", "/admin/export", "/erp/invoices", "/search", "/auth/token", "/portal/upload"]
PROTOCOLS = ["TCP", "UDP", "HTTPS", "SSH", "SMB", "DNS", "RDP"]

def rand_hash():
    return hashlib.sha256(str(random.random()).encode()).hexdigest()[:12]

def format_log(ts_str: str, host: str, source: str, severity: str, component: str, message: str) -> str:
    """Applies varied real-world log formatting styles."""
    style = random.choice(["syslog", "kv", "cef", "bracketed"])
    if style == "syslog":
        return f"{ts_str} {host} {component}[{random.randint(100, 9999)}]: [{source}] {severity} - {message}"
    elif style == "kv":
        return f"ts=\"{ts_str}\" host={host} src_sys={source} sev={severity} proc={component} msg=\"{message}\""
    elif style == "cef":
        return f"{ts_str} {host} CEF:0|SecOps|{source}|1.0|{component}|{severity}|msg={message}"
    else:
        return f"[{ts_str}] [{source}:{severity}] ({host}/{component}) {message}"

def generate_log_entry(ts_str: str) -> dict:
    src_ip = random.choice(EXTERNAL_IPS)
    int_ip = random.choice(INTERNAL_IPS)
    dst_ip = random.choice(INTERNAL_IPS)
    user = random.choice(USERS)
    host = random.choice(HOSTS)
    l_file = random.choice(LINUX_FILES)
    w_file = random.choice(WIN_FILES)
    endpoint = random.choice(ENDPOINTS)
    port = random.choice([22, 53, 80, 443, 445, 1433, 3306, 3389, 8080, 8443])

    attack_type = random.choices(
        population=[
            "Normal",
            "Brute Force",
            "SQL Injection",
            "DDoS",
            "Privilege Escalation",
            "Config Drift / Tampering",
            "Data Exfiltration",
            "Malware Execution",
            "Lateral Movement",
            "Port Scanning / Recon"
        ],
        weights=[30, 10, 9, 9, 8, 9, 7, 7, 6, 5],
        k=1
    )[0]

    if attack_type == "Normal":
        source = random.choice(["SIEM", "SCM"])
        sev = random.choice(["INFO", "NOTICE"])
        if source == "SIEM":
            comp, msg = random.choice([
                ("sshd", f"Accepted publickey for {user} from {int_ip} port {port} ssh2"),
                ("ngfw", f"Allowed outbound {random.choice(PROTOCOLS)} {int_ip} -> {src_ip}:{port} bytes={random.randint(200, 15000)}"),
                ("nginx", f"GET {endpoint} HTTP/1.1 200 OK client={int_ip} latency={random.randint(5, 120)}ms"),
                ("authd", f"Session opened for user {user} via Kerberos ticket from {int_ip}")
            ])
        else:
            comp, msg = random.choice([
                ("scm-agent", f"Baseline compliance check PASSED for {l_file} hash={rand_hash()} drift=0"),
                ("scm-audit", f"CIS benchmark verification complete on {host} score=98.4% status=COMPLIANT"),
                ("fim-daemon", f"Scheduled integrity scan finished on {w_file} changes_detected=0")
            ])

    elif attack_type == "Brute Force":
        source = "SIEM"
        sev = random.choice(["WARN", "HIGH"])
        attempts = random.randint(15, 250)
        comp, msg = random.choice([
            ("sshd", f"Failed password for invalid user {user} from {src_ip} port {port} ({attempts} attempts in 60s)"),
            ("ad-auth", f"Account lockout triggered for user={user} src={src_ip} failed_logins={attempts} proto=RDP"),
            ("waf", f"Credential stuffing detected on {endpoint} from {src_ip} req_count={attempts} status=401"),
            ("vpn-gw", f"Repeated IKEv2 authentication failure user={user} peer={src_ip} count={attempts}")
        ])

    elif attack_type == "SQL Injection":
        source = "SIEM"
        sev = random.choice(["HIGH", "CRITICAL"])
        comp, msg = random.choice([
            ("waf-engine", f"Blocked SQLi pattern on POST {endpoint} from {src_ip} rule_id=942100 action=BLOCK status=403"),
            ("db-monitor", f"Anomalous stacked query rejected on {host} user={user} src={int_ip} err=SYNTAX_VIOLATION"),
            ("ids-sensor", f"HTTP URI SQL injection signature matched src={src_ip} dst={dst_ip}:{port} uri={endpoint}?id=1")
        ])

    elif attack_type == "DDoS":
        source = "SIEM"
        sev = "CRITICAL"
        pps = random.randint(45000, 600000)
        comp, msg = random.choice([
            ("ngfw", f"SYN flood threshold exceeded on interface eth0 src={src_ip} dst={dst_ip} rate={pps}pps action=DROP"),
            ("ddos-mitigator", f"UDP amplification surge detected dst={dst_ip}:{port} bandwidth={random.randint(2, 45)}Gbps"),
            ("lb-edge", f"HTTP GET flood on {endpoint} active_conns={random.randint(10000, 95000)} action=RATE_LIMIT")
        ])

    elif attack_type == "Privilege Escalation":
        source = random.choice(["SCM", "SIEM"])
        sev = "CRITICAL"
        comp, msg = random.choice([
            ("scm-monitor", f"Unauthorized sudoers rule added on {host} by user={user} file=/etc/sudoers"),
            ("edr-agent", f"Token privilege adjustment detected on {host} user={user} target=SeDebugPrivilege"),
            ("auditd", f"SUID bit set on binary /tmp/helper by uid={random.randint(1000, 2000)} host={host}"),
            ("scm-policy", f"User {user} added to Domain Admins group outside change window on {host}")
        ])

    elif attack_type == "Config Drift / Tampering":
        source = "SCM"
        sev = random.choice(["HIGH", "CRITICAL"])
        comp, msg = random.choice([
            ("fim-daemon", f"File integrity violation file={l_file} expected={rand_hash()} actual={rand_hash()} action=ALERT"),
            ("scm-agent", f"SSH PermitRootLogin changed from 'no' to 'yes' in /etc/ssh/sshd_config on {host}"),
            ("scm-policy", f"Firewall rule drift detected on {host}: outbound port {port} opened without ticket"),
            ("scm-win", f"Unauthorized registry persistence key modified path={w_file} user={user}")
        ])

    elif attack_type == "Data Exfiltration":
        source = "SIEM"
        sev = "CRITICAL"
        mb = random.randint(500, 12000)
        comp, msg = random.choice([
            ("dlp-sensor", f"Anomalous outbound transfer {int_ip} -> {src_ip}:{port} volume={mb}MB proto=HTTPS"),
            ("dns-guard", f"High-entropy DNS tunneling suspected from {int_ip} queries={random.randint(800, 5000)}/min"),
            ("proxy", f"Unapproved bulk archive upload user={user} dst={src_ip} size={mb}MB file=db_dump.tar.gz")
        ])

    elif attack_type == "Malware Execution":
        source = "SIEM"
        sev = "CRITICAL"
        comp, msg = random.choice([
            ("edr-agent", f"Suspicious encoded script execution on {host} user={user} proc=powershell.exe action=QUARANTINE"),
            ("av-engine", f"Known cryptominer binary blocked on {host} file=/tmp/xmrig_worker hash={rand_hash()}"),
            ("edr-sensor", f"Unsigned process spawned from web service on {host} parent=nginx child=/bin/sh")
        ])

    elif attack_type == "Lateral Movement":
        source = "SIEM"
        sev = "HIGH"
        comp, msg = random.choice([
            ("smb-audit", f"Admin share ADMIN$ accessed from {int_ip} to {dst_ip} user={user} tool=PsExec_pattern"),
            ("edr-agent", f"Remote WMI process creation from {int_ip} targeting {dst_ip} account={user}"),
            ("sshd", f"Chained internal SSH hop detected {int_ip} -> {dst_ip} user={user} anomalous_path=true")
        ])

    elif attack_type == "Port Scanning / Recon":
        source = "SIEM"
        sev = random.choice(["WARN", "MEDIUM"])
        ports_hit = random.randint(40, 1024)
        comp, msg = random.choice([
            ("ngfw", f"Vertical port scan detected from {src_ip} targeting {dst_ip} unique_ports={ports_hit} action=BLOCK"),
            ("ids-sensor", f"TCP SYN stealth scan signature from {int_ip} across subnet 10.0.0.0/24 ports={ports_hit}"),
            ("waf-engine", f"Automated directory enumeration from {src_ip} 404_count={random.randint(100, 900)} in 30s")
        ])

    raw_log = format_log(ts_str, host, source, sev, comp, msg)

    return {
        "timestamp": ts_str,
        "log_source": source,
        "severity": sev,
        "log_text": raw_log,
        "predicted_attack_type": attack_type
    }

def build_dataset(num_rows: int, output_path: str):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    # Start 14 days ago and increment chronologically
    current_time = datetime.now() - timedelta(days=14)
    records = []

    for _ in range(num_rows):
        current_time += timedelta(seconds=random.randint(1, 90))
        ts_str = current_time.strftime("%Y-%m-%d %H:%M:%S")
        records.append(generate_log_entry(ts_str))

    df = pd.DataFrame(records)
    df.to_csv(output_path, index=False, encoding="utf-8")

    print(f"Saved {len(df)} rows to: {output_path}\n")
    print("Log Source Split:")
    print(df["log_source"].value_counts(), "\n")
    print("Attack Type Distribution:")
    print(df["predicted_attack_type"].value_counts())

if __name__ == "__main__":
    build_dataset(NUM_ROWS, OUTPUT_FILE)
    
    
