#!/usr/bin/env python3
"""把上游新版本摘要用 SMTP 发到邮箱。

由 .github/workflows/sync-upstream.yml 在检测到上游新 release 后调用。
全部参数走环境变量；没配置 SMTP 就静默跳过（exit 0），不影响 issue 通知。

环境变量：
  SMTP_HOST    SMTP 服务器，如 smtp.qq.com
  SMTP_PORT    端口，465=SSL，587/25=STARTTLS，默认 465
  SMTP_USER    登录账号（也是发件人）
  SMTP_PASS    授权码/密码
  MAIL_TO      收件人（多个用逗号分隔）
  REPORT_FILE  报告正文文件，默认 /tmp/report.md
  TAG          上游版本标签，用于主题
"""
import os
import smtplib
import ssl
import sys
from email.mime.text import MIMEText
from email.header import Header


def main() -> int:
    host = os.environ.get("SMTP_HOST", "").strip()
    user = os.environ.get("SMTP_USER", "").strip()
    to_raw = os.environ.get("MAIL_TO", "").strip()
    if not host or not user or not to_raw:
        print("未配置 SMTP_HOST/SMTP_USER/MAIL_TO，跳过邮件通知（issue 已开，GitHub 会推送）。")
        return 0

    port = int(os.environ.get("SMTP_PORT") or "465")
    pw = os.environ.get("SMTP_PASS", "")
    tag = os.environ.get("TAG", "").strip()
    report_file = os.environ.get("REPORT_FILE") or "/tmp/report.md"

    try:
        with open(report_file, encoding="utf-8") as f:
            body = f.read()[:40000]
    except FileNotFoundError:
        body = "（没有生成报告正文）"

    recipients = [x.strip() for x in to_raw.split(",") if x.strip()]
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = Header(f"[DSH Go] 上游新版本 {tag} 可用，需要你决定是否同步", "utf-8")
    msg["From"] = user
    msg["To"] = ", ".join(recipients)

    ctx = ssl.create_default_context()
    try:
        if port == 465:
            with smtplib.SMTP_SSL(host, port, context=ctx, timeout=30) as s:
                s.login(user, pw)
                s.sendmail(user, recipients, msg.as_string())
        else:
            with smtplib.SMTP(host, port, timeout=30) as s:
                s.ehlo()
                s.starttls(context=ctx)
                s.ehlo()
                s.login(user, pw)
                s.sendmail(user, recipients, msg.as_string())
        print(f"邮件已发送到 {', '.join(recipients)}")
    except Exception as e:  # noqa: BLE001 - 邮件失败不该让整个检测失败
        print(f"邮件发送失败（不影响 issue 通知）：{e!r}", file=sys.stderr)
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
