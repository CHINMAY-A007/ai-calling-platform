"""Multi-format report generators (CSV, PDF, Word DOCX, Charts, Email HTML) for AICall."""

from __future__ import annotations

import base64
import csv
import html as _html
import io
from typing import Any

from loguru import logger


def _esc(val: Any) -> str:
    return _html.escape(str(val if val is not None else ""))


def render_hourly_chart_png(dataset: dict) -> bytes:
    """Render Call Volume by Hour bar chart as crisp PNG bytes."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    hourly = dataset.get("hourly_rows") or []
    labels = [str(h.get("label") or h.get("hour") or "") for h in hourly]
    short_labels = []
    for lbl in labels:
        part = lbl.split("–")[0].strip() if "–" in lbl else lbl
        short_labels.append(part)
    values = [int(h.get("calls") or 0) for h in hourly]

    fig, ax = plt.subplots(figsize=(7.2, 3.1), dpi=160)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")

    if not short_labels:
        short_labels = ["No Data"]
        values = [0]

    bars = ax.bar(short_labels, values, color="#1E40AF", width=0.58, edgecolor="#1E3A5F", linewidth=0.6)
    max_val = max(values) if values else 1
    ax.set_ylim(0, max(max_val * 1.18, 5))
    ax.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.set_title("Calls by Hour (IST)", fontsize=11, fontweight="bold", color="#1E3A5F", pad=10)
    ax.set_ylabel("Calls", fontsize=9, color="#475569")
    ax.tick_params(axis="x", labelsize=8, colors="#334155", rotation=25 if len(short_labels) > 7 else 0)
    ax.tick_params(axis="y", labelsize=8, colors="#334155")

    for bar, val in zip(bars, values):
        if val > 0:
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                bar.get_height() + (max_val * 0.025 if max_val else 0.1),
                str(val),
                ha="center",
                va="bottom",
                fontsize=7.5,
                fontweight="bold",
                color="#1E3A5F",
            )

    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=160)
    plt.close(fig)
    return buf.getvalue()


def render_outcome_chart_png(dataset: dict) -> bytes:
    """Render Outcome Disposition Breakdown horizontal bar chart as PNG bytes."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    kpis = dataset.get("kpis") or {}
    items = [
        ("Interested", int(kpis.get("interested", 0)), "#15803D"),
        ("Call Back", int(kpis.get("callback", 0)), "#0284C7"),
        ("Converted", int(kpis.get("converted", 0)), "#0D9488"),
        ("No Response", int(kpis.get("no_response", 0)), "#D97706"),
        ("Voice Mail", int(kpis.get("voice_mail", 0)), "#7C3AED"),
        ("Not Interested", int(kpis.get("not_interested", 0)), "#64748B"),
        ("Failed", int(kpis.get("failed", 0)), "#DC2626"),
    ]
    non_zero = [it for it in items if it[1] > 0]
    if not non_zero:
        non_zero = items[:4]

    labels = [it[0] for it in reversed(non_zero)]
    vals = [it[1] for it in reversed(non_zero)]
    colors = [it[2] for it in reversed(non_zero)]

    fig, ax = plt.subplots(figsize=(6.4, 3.1), dpi=160)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")

    bars = ax.barh(labels, vals, color=colors, height=0.58)
    max_val = max(vals) if vals else 1
    ax.set_xlim(0, max(max_val * 1.2, 4))
    ax.grid(axis="x", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.set_title("Disposition Distribution", fontsize=11, fontweight="bold", color="#1E3A5F", pad=10)
    ax.tick_params(axis="both", labelsize=8.5, colors="#334155")

    for bar, val in zip(bars, vals):
        ax.text(
            bar.get_width() + (max_val * 0.02 if max_val else 0.1),
            bar.get_y() + bar.get_height() / 2.0,
            str(val),
            va="center",
            ha="left",
            fontsize=8,
            fontweight="bold",
            color="#1E293B",
        )

    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=160)
    plt.close(fig)
    return buf.getvalue()


def generate_csv_report(dataset: dict) -> bytes:
    """Export Structured Call Data as UTF-8 BOM CSV so Excel opens Indic scripts cleanly."""
    buf = io.StringIO()
    writer = csv.writer(buf, quoting=csv.QUOTE_MINIMAL)
    headers = [
        "Record ID",
        "Customer Name",
        "Phone",
        "Call Date",
        "Call Time",
        "Call Hour",
        "Campaign",
        "Connection Status",
        "Customer Spoke?",
        "Engagement Category",
        "Disposition",
        "Follow-up Priority",
        "Standard Next Action",
        "Callback Window",
        "Duration (s)",
        "Emotion",
        "Transcript",
    ]
    writer.writerow(headers)

    for idx, row in enumerate(dataset.get("rows") or [], start=1):
        writer.writerow([
            idx,
            row.get("name", ""),
            row.get("phone", ""),
            row.get("call_date", ""),
            row.get("call_time", ""),
            row.get("call_hour") if row.get("call_hour") is not None else "",
            row.get("campaign", ""),
            row.get("connection_status", ""),
            row.get("customer_spoke", ""),
            row.get("engagement_category", ""),
            row.get("disposition", ""),
            row.get("followup_priority", ""),
            row.get("next_action", ""),
            row.get("callback_window", ""),
            row.get("duration_sec", 0),
            row.get("emotion", "Neutral"),
            row.get("transcript") or row.get("summary") or "No transcript available",
        ])

    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def _badge_color(disposition: str) -> tuple[str, str]:
    d = (disposition or "").lower()
    if "interested" in d and "not" not in d:
        return ("#DCFCE7", "#166534")
    if "converted" in d or "done" in d:
        return ("#CCFBF1", "#115E59")
    if "callback" in d or "call back" in d:
        return ("#E0F2FE", "#075985")
    if "failed" in d:
        return ("#FEE2E2", "#991B1B")
    if "voice mail" in d or "voicemail" in d or "no response" in d:
        return ("#FEF3C7", "#92400E")
    return ("#F1F5F9", "#334155")


def build_email_html(dataset: dict, *, inline_cid: bool = False) -> str:
    """Build AICall branded executive HTML email matching reference summary layout."""
    brand = _esc(dataset.get("brand_name") or "AICall")
    title = _esc(dataset.get("title") or f"{brand} Call Report")
    scope_label = _esc(dataset.get("scope_label") or "All Campaigns")
    date_label = _esc(dataset.get("date_label") or "All Dates")
    generated_at = _esc(dataset.get("generated_at") or "")
    window_str = _esc(dataset.get("window_str") or "—")
    outcomes_str = _esc(", ".join(o.replace("_", " ").title() for o in (dataset.get("outcomes_filter") or ["all"])))

    kpis = dataset.get("kpis") or {}
    total = int(kpis.get("total", 0))
    connected = int(kpis.get("connected", 0))
    connect_rate = kpis.get("connect_rate", 0.0)
    engaged = int(kpis.get("engaged", 0))
    interested = int(kpis.get("interested", 0))
    callback = int(kpis.get("callback", 0))
    converted = int(kpis.get("converted", 0))
    failed = int(kpis.get("failed", 0))

    funnel_rows_html = ""
    for f_row in dataset.get("funnel_rows") or []:
        indent = int(f_row.get("indent") or 0)
        pad_left = "22px" if indent else "10px"
        weight = "600" if indent == 0 else "400"
        bg = "#F8FAFC" if indent == 0 else "#FFFFFF"
        funnel_rows_html += (
            f'<tr style="background:{bg};">'
            f'<td style="padding:6px 10px 6px {pad_left};border-bottom:1px solid #E2E8F0;font-weight:{weight};color:#0F172A;">{_esc(f_row["outcome"])}</td>'
            f'<td style="padding:6px 10px;border-bottom:1px solid #E2E8F0;text-align:right;font-weight:{weight};color:#0F172A;">{int(f_row["count"])}</td>'
            f'<td style="padding:6px 10px;border-bottom:1px solid #E2E8F0;text-align:right;color:#475569;">{float(f_row["pct"])*100:.2f}%</td>'
            f'</tr>'
        )

    followup_rows_html = ""
    for act in dataset.get("followup_rows") or []:
        followup_rows_html += (
            f'<tr>'
            f'<td style="padding:6px 10px;border-bottom:1px solid #E2E8F0;font-weight:600;color:#1E3A5F;">{_esc(act["priority"])}</td>'
            f'<td style="padding:6px 10px;border-bottom:1px solid #E2E8F0;text-align:right;font-weight:700;color:#0F172A;">{int(act["count"])}</td>'
            f'<td style="padding:6px 10px;border-bottom:1px solid #E2E8F0;color:#334155;">{_esc(act["action"])}</td>'
            f'</tr>'
        )

    highlights = (dataset.get("highlights") or [])[:15]
    if highlights:
        hl_rows = ""
        for h in highlights:
            bg_c, fg_c = _badge_color(h.get("outcome", ""))
            hl_rows += (
                f'<tr>'
                f'<td style="padding:7px 8px;border-bottom:1px solid #E2E8F0;white-space:nowrap;color:#334155;">{_esc(h["date"])}<br><span style="color:#64748B;font-size:11px;">{_esc(h["time"])}</span></td>'
                f'<td style="padding:7px 8px;border-bottom:1px solid #E2E8F0;"><span style="background:{bg_c};color:{fg_c};padding:2px 7px;border-radius:10px;font-size:11px;font-weight:600;white-space:nowrap;">{_esc(h["outcome"])}</span></td>'
                f'<td style="padding:7px 8px;border-bottom:1px solid #E2E8F0;font-weight:600;color:#0F172A;">{_esc(h["customer"])}</td>'
                f'<td style="padding:7px 8px;border-bottom:1px solid #E2E8F0;color:#475569;font-size:12px;">{_esc(h["notes"])}</td>'
                f'</tr>'
            )
    else:
        hl_rows = '<tr><td colspan="4" style="padding:10px;color:#64748B;text-align:center;">No Interested or Callback leads in the selected filter window. See attached report for all calls.</td></tr>'

    flags_html = ""
    for fl in dataset.get("flags") or []:
        flags_html += f'<li style="margin:4px 0;color:#78350F;">{_esc(fl)}</li>'

    chart_block = ""
    if inline_cid:
        chart_block = (
            '<div style="margin:18px 0;text-align:center;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:8px;padding:12px;">'
            '<img src="cid:hourly_chart" alt="Calls by Hour Chart" style="max-width:100%;height:auto;border-radius:4px;" />'
            '</div>'
        )

    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"></head>
<body style="margin:0;padding:0;background:#F1F5F9;font-family:Segoe UI,Arial,Helvetica,sans-serif;color:#0F172A;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#F1F5F9;padding:24px 12px;">
    <tr>
      <td align="center">
        <table role="presentation" width="680" cellspacing="0" cellpadding="0" style="max-width:680px;width:100%;background:#FFFFFF;border-radius:10px;overflow:hidden;border:1px solid #CBD5E1;">
          <tr>
            <td style="background:#1E3A5F;padding:20px 24px;color:#FFFFFF;">
              <div style="font-size:11px;letter-spacing:1.4px;text-transform:uppercase;color:#93C5FD;font-weight:700;">{brand} AI Voice Operations</div>
              <div style="font-size:20px;font-weight:700;margin-top:4px;">{title}</div>
              <div style="font-size:12px;color:#E2E8F0;margin-top:6px;">
                Date Filter: <strong>{date_label}</strong> &nbsp;|&nbsp; Scope: <strong>{scope_label}</strong> &nbsp;|&nbsp; Outcomes: <strong>{outcomes_str}</strong>
              </div>
            </td>
          </tr>
          <tr>
            <td style="padding:18px 24px;">
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:6px;margin-bottom:18px;font-size:12px;">
                <tr>
                  <td style="padding:8px 12px;border-bottom:1px solid #E2E8F0;color:#64748B;"><strong>Report Generated</strong></td>
                  <td style="padding:8px 12px;border-bottom:1px solid #E2E8F0;color:#0F172A;">{generated_at}</td>
                  <td style="padding:8px 12px;border-bottom:1px solid #E2E8F0;color:#64748B;"><strong>Call Window</strong></td>
                  <td style="padding:8px 12px;border-bottom:1px solid #E2E8F0;color:#0F172A;">{window_str}</td>
                </tr>
                <tr>
                  <td style="padding:8px 12px;color:#64748B;"><strong>Connect Rate</strong></td>
                  <td style="padding:8px 12px;color:#1D4ED8;font-weight:700;">{connect_rate:.1f}%</td>
                  <td style="padding:8px 12px;color:#64748B;"><strong>Priority Leads</strong></td>
                  <td style="padding:8px 12px;color:#15803D;font-weight:700;">{interested + callback} ({interested} Interested, {callback} Callback)</td>
                </tr>
              </table>

              <table role="presentation" width="100%" cellspacing="8" cellpadding="0" style="margin-bottom:16px;">
                <tr>
                  <td width="25%" style="background:#EFF6FF;border:1px solid #BFDBFE;border-radius:8px;padding:12px;text-align:center;">
                    <div style="font-size:11px;font-weight:700;color:#1E3A5F;text-transform:uppercase;">Total Calls</div>
                    <div style="font-size:24px;font-weight:800;color:#1D4ED8;margin-top:4px;">{total}</div>
                  </td>
                  <td width="25%" style="background:#EFF6FF;border:1px solid #BFDBFE;border-radius:8px;padding:12px;text-align:center;">
                    <div style="font-size:11px;font-weight:700;color:#1E3A5F;text-transform:uppercase;">Connected</div>
                    <div style="font-size:24px;font-weight:800;color:#1D4ED8;margin-top:4px;">{connected}</div>
                  </td>
                  <td width="25%" style="background:#ECFDF5;border:1px solid #A7F3D0;border-radius:8px;padding:12px;text-align:center;">
                    <div style="font-size:11px;font-weight:700;color:#14532D;text-transform:uppercase;">Engaged</div>
                    <div style="font-size:24px;font-weight:800;color:#15803D;margin-top:4px;">{engaged}</div>
                  </td>
                  <td width="25%" style="background:#FEF2F2;border:1px solid #FECACA;border-radius:8px;padding:12px;text-align:center;">
                    <div style="font-size:11px;font-weight:700;color:#7F1D1D;text-transform:uppercase;">Failed / Closed</div>
                    <div style="font-size:24px;font-weight:800;color:#DC2626;margin-top:4px;">{failed} / {converted}</div>
                  </td>
                </tr>
              </table>

              <div style="font-size:14px;font-weight:700;color:#1E3A5F;margin:14px 0 8px 0;">Call Outcome Funnel</div>
              <table width="100%" cellspacing="0" cellpadding="0" style="border:1px solid #CBD5E1;border-collapse:collapse;font-size:13px;margin-bottom:16px;">
                <thead>
                  <tr style="background:#1E3A5F;color:#FFFFFF;">
                    <th align="left" style="padding:8px 10px;">Call Outcome</th>
                    <th align="right" style="padding:8px 10px;">Count</th>
                    <th align="right" style="padding:8px 10px;">% of Total</th>
                  </tr>
                </thead>
                <tbody>{funnel_rows_html}</tbody>
              </table>

              <div style="font-size:14px;font-weight:700;color:#1E3A5F;margin:14px 0 8px 0;">Recommended Follow-Up Actions</div>
              <table width="100%" cellspacing="0" cellpadding="0" style="border:1px solid #CBD5E1;border-collapse:collapse;font-size:13px;margin-bottom:16px;">
                <thead>
                  <tr style="background:#1E3A5F;color:#FFFFFF;">
                    <th align="left" style="padding:8px 10px;">Priority</th>
                    <th align="right" style="padding:8px 10px;">Count</th>
                    <th align="left" style="padding:8px 10px;">Recommended Action</th>
                  </tr>
                </thead>
                <tbody>{followup_rows_html}</tbody>
              </table>

              {chart_block}

              <div style="font-size:14px;font-weight:700;color:#1E3A5F;margin:14px 0 8px 0;">Actionable Leads &amp; Highlights (Top {len(highlights)})</div>
              <table width="100%" cellspacing="0" cellpadding="0" style="border:1px solid #CBD5E1;border-collapse:collapse;font-size:12.5px;margin-bottom:16px;">
                <thead>
                  <tr style="background:#1E3A5F;color:#FFFFFF;">
                    <th align="left" style="padding:7px 8px;">Date / Time</th>
                    <th align="left" style="padding:7px 8px;">Outcome</th>
                    <th align="left" style="padding:7px 8px;">Customer</th>
                    <th align="left" style="padding:7px 8px;">Summary / Next Step</th>
                  </tr>
                </thead>
                <tbody>{hl_rows}</tbody>
              </table>

              {(f'<div style="background:#FFFBEB;border:1px solid #FDE68A;border-left:4px solid #D97706;border-radius:6px;padding:10px 14px;margin-bottom:14px;"><div style="font-size:13px;font-weight:700;color:#92400E;margin-bottom:4px;">Operational Highlights</div><ul style="margin:0;padding-left:18px;font-size:12.5px;">{flags_html}</ul></div>' if flags_html else '')}

              <div style="font-size:11.5px;color:#64748B;border-top:1px solid #E2E8F0;padding-top:12px;margin-top:8px;">
                Generated automatically by <strong>{brand}</strong> Voice Platform &middot; Attached files contain complete call transcripts &amp; analytics.
              </div>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


def generate_pdf_report(dataset: dict) -> bytes:
    """Render an executive AICall PDF report with WeasyPrint and embedded Matplotlib charts."""
    from weasyprint import HTML

    brand = _esc(dataset.get("brand_name") or "AICall")
    title = _esc(dataset.get("title") or f"{brand} Call Report")
    scope_label = _esc(dataset.get("scope_label") or "All Campaigns")
    date_label = _esc(dataset.get("date_label") or "All Dates")
    generated_at = _esc(dataset.get("generated_at") or "")
    window_str = _esc(dataset.get("window_str") or "—")
    outcomes_str = _esc(", ".join(o.replace("_", " ").title() for o in (dataset.get("outcomes_filter") or ["all"])))

    hourly_b64 = base64.b64encode(render_hourly_chart_png(dataset)).decode("ascii")
    outcome_b64 = base64.b64encode(render_outcome_chart_png(dataset)).decode("ascii")

    kpis = dataset.get("kpis") or {}
    funnel_html = ""
    for f_row in dataset.get("funnel_rows") or []:
        indent = int(f_row.get("indent") or 0)
        pad = "18px" if indent else "7px"
        fw = "700" if indent == 0 else "400"
        bg = "#F8FAFC" if indent == 0 else "#FFFFFF"
        funnel_html += (
            f'<tr style="background:{bg}">'
            f'<td style="padding-left:{pad};font-weight:{fw}">{_esc(f_row["outcome"])}</td>'
            f'<td class="num" style="font-weight:{fw}">{int(f_row["count"])}</td>'
            f'<td class="num">{float(f_row["pct"])*100:.2f}%</td>'
            f'</tr>'
        )

    followup_html = ""
    for act in dataset.get("followup_rows") or []:
        followup_html += (
            f'<tr>'
            f'<td style="font-weight:600;color:#1E3A5F">{_esc(act["priority"])}</td>'
            f'<td class="num" style="font-weight:700">{int(act["count"])}</td>'
            f'<td>{_esc(act["action"])}</td>'
            f'</tr>'
        )

    rows = (dataset.get("rows") or [])[:150]
    call_rows_html = ""
    for idx, r in enumerate(rows, start=1):
        bg_c, fg_c = _badge_color(r.get("disposition", ""))
        tr_short = (r.get("transcript") or r.get("summary") or "No transcript available")[:240]
        call_rows_html += (
            f'<tr>'
            f'<td class="num">{idx}</td>'
            f'<td><strong>{_esc(r.get("name"))}</strong><br><span class="muted">{_esc(r.get("phone"))}</span></td>'
            f'<td class="nowrap">{_esc(r.get("call_date"))}<br><span class="muted">{_esc(r.get("call_time"))} ({int(r.get("duration_sec") or 0)}s)</span></td>'
            f'<td>{_esc(r.get("campaign"))}</td>'
            f'<td><span class="pill" style="background:{bg_c};color:{fg_c}">{_esc(r.get("disposition"))}</span><br><span class="muted">{_esc(r.get("followup_priority"))}</span></td>'
            f'<td class="tr-cell">{_esc(tr_short)}</td>'
            f'</tr>'
        )
    if not call_rows_html:
        call_rows_html = '<tr><td colspan="6" style="text-align:center;color:#64748B;padding:14px">No call records match the selected filters.</td></tr>'

    html_doc = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  @page {{ size: A4 landscape; margin: 12mm; }}
  body {{
    font-family: 'Noto Sans', 'Noto Sans Devanagari', 'Noto Sans Gujarati', 'DejaVu Sans', sans-serif;
    color: #0F172A;
    font-size: 9.5pt;
    margin: 0;
  }}
  .banner {{
    background: #1E3A5F;
    color: #FFFFFF;
    padding: 14px 18px;
    border-radius: 6px;
    margin-bottom: 12px;
  }}
  .brand-kicker {{ font-size: 8pt; letter-spacing: 1.5px; text-transform: uppercase; color: #93C5FD; font-weight: 700; }}
  .title {{ font-size: 16pt; font-weight: 700; margin-top: 2px; }}
  .subtitle {{ font-size: 8.5pt; color: #E2E8F0; margin-top: 4px; }}
  .kpi-grid {{ width: 100%; border-collapse: separate; border-spacing: 8px 0; margin: 0 -8px 12px -8px; }}
  .kpi-card {{
    width: 25%;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 9px 10px;
    text-align: center;
    background: #EFF6FF;
  }}
  .kpi-card.green {{ background: #ECFDF5; border-color: #A7F3D0; }}
  .kpi-card.amber {{ background: #FFFBEB; border-color: #FDE68A; }}
  .kpi-lbl {{ font-size: 7.5pt; text-transform: uppercase; color: #475569; font-weight: 700; }}
  .kpi-val {{ font-size: 18pt; font-weight: 800; color: #1E3A5F; margin-top: 2px; }}
  .kpi-card.green .kpi-val {{ color: #15803D; }}
  .kpi-card.amber .kpi-val {{ color: #B45309; }}
  .two-col {{ width: 100%; border-collapse: separate; border-spacing: 10px 0; margin: 0 -10px 10px -10px; }}
  .col-half {{ width: 50%; vertical-align: top; }}
  h3 {{ font-size: 10.5pt; color: #1E3A5F; margin: 8px 0 5px 0; border-bottom: 1.5px solid #1E3A5F; padding-bottom: 3px; }}
  table.data {{ width: 100%; border-collapse: collapse; font-size: 8.3pt; margin-bottom: 10px; }}
  table.data th {{ background: #1E3A5F; color: #FFFFFF; padding: 5px 7px; text-align: left; font-weight: 700; }}
  table.data td {{ padding: 4.5px 7px; border-bottom: 1px solid #E2E8F0; vertical-align: top; }}
  table.data th.num, table.data td.num {{ text-align: right; }}
  .charts-row {{ width: 100%; border-collapse: separate; border-spacing: 10px 0; margin: 6px -10px 10px -10px; page-break-inside: avoid; }}
  .chart-box {{ width: 50%; border: 1px solid #E2E8F0; border-radius: 6px; padding: 6px; text-align: center; background: #FFFFFF; }}
  .chart-box img {{ width: 100%; height: auto; }}
  .pill {{ display: inline-block; padding: 1.5px 6px; border-radius: 8px; font-size: 7.5pt; font-weight: 700; }}
  .muted {{ color: #64748B; font-size: 7.5pt; }}
  .nowrap {{ white-space: nowrap; }}
  .tr-cell {{ max-width: 260px; word-wrap: break-word; line-height: 1.3; }}
  .page-break {{ page-break-before: always; }}
</style>
</head>
<body>
  <div class="banner">
    <div class="brand-kicker">{brand} AI Voice Operations &mdash; Executive Report</div>
    <div class="title">{title}</div>
    <div class="subtitle">
      Date Filter: <strong>{date_label}</strong> &nbsp;|&nbsp;
      Scope: <strong>{scope_label}</strong> &nbsp;|&nbsp;
      Outcomes: <strong>{outcomes_str}</strong> &nbsp;|&nbsp;
      Window: <strong>{window_str}</strong> &nbsp;|&nbsp;
      Generated: {generated_at}
    </div>
  </div>

  <table class="kpi-grid">
    <tr>
      <td class="kpi-card"><div class="kpi-lbl">Total Calls</div><div class="kpi-val">{int(kpis.get('total', 0))}</div></td>
      <td class="kpi-card"><div class="kpi-lbl">Connected ({float(kpis.get('connect_rate', 0)):.1f}%)</div><div class="kpi-val">{int(kpis.get('connected', 0))}</div></td>
      <td class="kpi-card green"><div class="kpi-lbl">Customer Engaged</div><div class="kpi-val">{int(kpis.get('engaged', 0))}</div></td>
      <td class="kpi-card amber"><div class="kpi-lbl">Interested / Callback</div><div class="kpi-val">{int(kpis.get('interested', 0))} / {int(kpis.get('callback', 0))}</div></td>
    </tr>
  </table>

  <table class="two-col">
    <tr>
      <td class="col-half">
        <h3>Call Outcome Funnel</h3>
        <table class="data">
          <thead><tr><th>Outcome</th><th class="num">Count</th><th class="num">% of Total</th></tr></thead>
          <tbody>{funnel_html}</tbody>
        </table>
      </td>
      <td class="col-half">
        <h3>Recommended Follow-Up Actions</h3>
        <table class="data">
          <thead><tr><th>Priority</th><th class="num">Count</th><th>Recommended Action</th></tr></thead>
          <tbody>{followup_html}</tbody>
        </table>
      </td>
    </tr>
  </table>

  <table class="charts-row">
    <tr>
      <td class="chart-box"><img src="data:image/png;base64,{hourly_b64}" alt="Hourly Volume" /></td>
      <td class="chart-box"><img src="data:image/png;base64,{outcome_b64}" alt="Outcome Breakdown" /></td>
    </tr>
  </table>

  <div class="page-break"></div>
  <h3>Structured Call Log ({len(rows)} shown of {len(dataset.get('rows') or [])} total filtered records)</h3>
  <table class="data">
    <thead>
      <tr>
        <th class="num">#</th>
        <th>Customer</th>
        <th>Date / Time</th>
        <th>Campaign</th>
        <th>Disposition &amp; Priority</th>
        <th>Transcript / Summary</th>
      </tr>
    </thead>
    <tbody>{call_rows_html}</tbody>
  </table>
</body>
</html>"""
    return HTML(string=html_doc).write_pdf()


def generate_word_report(dataset: dict) -> bytes:
    """Build a styled AICall Word (.docx) executive summary + structured call log."""
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor

    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(0.6)
    section.bottom_margin = Inches(0.6)
    section.left_margin = Inches(0.65)
    section.right_margin = Inches(0.65)

    brand = str(dataset.get("brand_name") or "AICall")
    title = str(dataset.get("title") or f"{brand} Call Report")

    kicker = doc.add_paragraph()
    kr = kicker.add_run(f"{brand.upper()} AI VOICE OPERATIONS — EXECUTIVE REPORT")
    kr.bold = True
    kr.font.size = Pt(9)
    kr.font.color.rgb = RGBColor(0x1D, 0x4E, 0xD8)

    heading = doc.add_heading(title, level=1)
    for run in heading.runs:
        run.font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)

    meta_p = doc.add_paragraph()
    meta_run = meta_p.add_run(
        f"Scope: {dataset.get('scope_label', 'All')}   |   "
        f"Date Filter: {dataset.get('date_label', 'All Dates')}   |   "
        f"Window: {dataset.get('window_str', '—')}   |   "
        f"Generated: {dataset.get('generated_at', '')}"
    )
    meta_run.font.size = Pt(9.5)
    meta_run.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

    # KPI Summary Table
    kpis = dataset.get("kpis") or {}
    doc.add_heading("Key Performance Metrics", level=2)
    kpi_tbl = doc.add_table(rows=2, cols=5)
    kpi_tbl.style = "Table Grid"
    kpi_headers = ["Total Calls", "Connected", "Connect Rate", "Engaged", "Interested / Callback"]
    kpi_vals = [
        str(int(kpis.get("total", 0))),
        str(int(kpis.get("connected", 0))),
        f"{float(kpis.get('connect_rate', 0)):.1f}%",
        str(int(kpis.get("engaged", 0))),
        f"{int(kpis.get('interested', 0))} / {int(kpis.get('callback', 0))}",
    ]
    for c_i, h_text in enumerate(kpi_headers):
        cell = kpi_tbl.cell(0, c_i)
        cell.text = h_text
        if cell.paragraphs and cell.paragraphs[0].runs:
            cell.paragraphs[0].runs[0].bold = True
    for c_i, v_text in enumerate(kpi_vals):
        cell = kpi_tbl.cell(1, c_i)
        cell.text = v_text
        if cell.paragraphs and cell.paragraphs[0].runs:
            cell.paragraphs[0].runs[0].bold = True

    # Funnel Table
    doc.add_heading("Call Outcome Funnel", level=2)
    f_rows = dataset.get("funnel_rows") or []
    f_tbl = doc.add_table(rows=1 + len(f_rows), cols=3)
    f_tbl.style = "Table Grid"
    for c_i, h_text in enumerate(["Call Outcome", "Count", "% of Total"]):
        c = f_tbl.cell(0, c_i)
        c.text = h_text
        if c.paragraphs and c.paragraphs[0].runs:
            c.paragraphs[0].runs[0].bold = True
    for r_i, item in enumerate(f_rows, start=1):
        f_tbl.cell(r_i, 0).text = str(item.get("outcome", ""))
        f_tbl.cell(r_i, 1).text = str(int(item.get("count", 0)))
        f_tbl.cell(r_i, 2).text = f"{float(item.get('pct', 0))*100:.2f}%"

    # Follow-Up Table
    doc.add_heading("Recommended Follow-Up Actions", level=2)
    act_rows = dataset.get("followup_rows") or []
    act_tbl = doc.add_table(rows=1 + len(act_rows), cols=3)
    act_tbl.style = "Table Grid"
    for c_i, h_text in enumerate(["Priority", "Count", "Recommended Action"]):
        c = act_tbl.cell(0, c_i)
        c.text = h_text
        if c.paragraphs and c.paragraphs[0].runs:
            c.paragraphs[0].runs[0].bold = True
    for r_i, item in enumerate(act_rows, start=1):
        act_tbl.cell(r_i, 0).text = str(item.get("priority", ""))
        act_tbl.cell(r_i, 1).text = str(int(item.get("count", 0)))
        act_tbl.cell(r_i, 2).text = str(item.get("action", ""))

    # Embedded Visualizations
    doc.add_heading("Call Visualizations", level=2)
    try:
        hourly_png = render_hourly_chart_png(dataset)
        doc.add_picture(io.BytesIO(hourly_png), width=Inches(6.4))
    except Exception as e:
        logger.warning("Word hourly chart embed skipped: {}", e)
    try:
        outcome_png = render_outcome_chart_png(dataset)
        doc.add_picture(io.BytesIO(outcome_png), width=Inches(6.0))
    except Exception as e:
        logger.warning("Word outcome chart embed skipped: {}", e)

    # Structured Call Log Appendix (cap cleanly at 250 rows for fast DOCX generation)
    rows = (dataset.get("rows") or [])[:250]
    doc.add_page_break()
    doc.add_heading(f"Structured Call Data ({len(rows)} of {len(dataset.get('rows') or [])} records)", level=2)
    c_tbl = doc.add_table(rows=1 + max(len(rows), 1), cols=6)
    c_tbl.style = "Table Grid"
    for c_i, h_text in enumerate(["#", "Customer & Phone", "Date / Time", "Campaign", "Disposition", "Transcript / Notes"]):
        c = c_tbl.cell(0, c_i)
        c.text = h_text
        if c.paragraphs and c.paragraphs[0].runs:
            c.paragraphs[0].runs[0].bold = True
    if not rows:
        c_tbl.cell(1, 0).text = "—"
        c_tbl.cell(1, 1).text = "No call records match the selected filters."
    else:
        for r_i, r in enumerate(rows, start=1):
            c_tbl.cell(r_i, 0).text = str(r_i)
            c_tbl.cell(r_i, 1).text = f"{r.get('name', '')}\n{r.get('phone', '')}"
            c_tbl.cell(r_i, 2).text = f"{r.get('call_date', '')} {r.get('call_time', '')} ({int(r.get('duration_sec') or 0)}s)"
            c_tbl.cell(r_i, 3).text = str(r.get("campaign", ""))
            c_tbl.cell(r_i, 4).text = f"{r.get('disposition', '')}\n{r.get('followup_priority', '')}"
            c_tbl.cell(r_i, 5).text = str(r.get("transcript") or r.get("summary") or "No transcript available")[:280]

    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()
