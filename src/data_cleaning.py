from pathlib import Path
import json
import pandas as pd


ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CLEANED = ROOT / "data" / "cleaned"
OUTPUT = ROOT / "output"

CLEANED.mkdir(parents=True, exist_ok=True)
OUTPUT.mkdir(parents=True, exist_ok=True)


RISK_ORDER = {
    "Critical": 4,
    "High": 3,
    "Medium": 2,
    "Low": 1,
}

LABEL_ORDER = {
    "Public": 1,
    "Internal": 2,
    "Confidential": 3,
    "Restricted": 4,
    "Unlabelled": 0,
}


def fix_text(value):
    if pd.isna(value):
        return value
    return str(value).strip().replace("â€\"", "–").replace("â€“", "–")


def normalize_label(label):
    if pd.isna(label) or str(label).strip() == "":
        return "Unlabelled"

    label = fix_text(label)

    old_label_map = {
        "General": "Public",
        "Confidential / All Employees": "Confidential",
        "Confidential / Trusted People": "Confidential",
        "Confidential / Anyone (not protected)": "Confidential",
        "Highly Confidential / All Employees": "Restricted",
        "Highly Confidential / Specific People": "Restricted",
    }

    return old_label_map.get(label, label)


def infer_recommended_label(row):
    site_name = str(row.get("site_name", "")).lower()
    detections = str(row.get("detection_types", "")).lower()

    if any(x in detections for x in ["privileged_keyword", "security_sensitive"]):
        return "Restricted"

    if any(x in site_name for x in ["closed", "leadership", "reorg", "legal opinion", "incident response"]):
        return "Restricted"

    if any(x in detections for x in ["sin", "pii_bundle", "creditcard", "budgetpattern", "apikey_secret", "audit_finding"]):
        return "Confidential"

    if any(x in site_name for x in ["payroll", "benefits", "contracts", "audit", "expense"]):
        return "Confidential"

    if "public" in site_name or "media release" in site_name:
        return "Public"

    return "Internal"


def pii_score(total_pii_matches):
    if total_pii_matches >= 100:
        return 3
    if total_pii_matches >= 20:
        return 2
    if total_pii_matches > 0:
        return 1
    return 0


def sensitivity_score(recommended_label):
    return {
        "Restricted": 4,
        "Confidential": 3,
        "Internal": 1,
        "Public": 0,
        "Unlabelled": 0,
    }.get(recommended_label, 0)


def calculate_risk_score(row):
    score = 0
    reasons = []

    recommended_label = row["recommended_label"]
    total_pii = row["total_pii_matches"]

    anonymous = bool(row["has_anonymous_links_clean"]) or row["anonymous_link_count"] > 0
    external = row["external_guests_clean"] > 0 or row["external_link_count"] > 0
    unlabelled = row["normalized_label"] == "Unlabelled"
    label_mismatch = bool(row["label_mismatch"])
    copilot_reachable = bool(row["copilot_reachable"])

    sensitivity_points = sensitivity_score(recommended_label)
    if sensitivity_points:
        score += sensitivity_points
        reasons.append(f"Recommended label {recommended_label}: +{sensitivity_points}")

    pii_points = pii_score(total_pii)
    if pii_points:
        score += pii_points
        reasons.append(f"PII matches {total_pii}: +{pii_points}")

    if anonymous:
        score += 4
        reasons.append("Anonymous links: +4")

    if row["external_guests_clean"] > 0:
        score += 2
        reasons.append("External guests: +2")

    if row["external_link_count"] > 0:
        score += 2
        reasons.append("External sharing links: +2")

    if unlabelled:
        score += 2
        reasons.append("Unlabelled site: +2")

    if label_mismatch:
        score += 2
        reasons.append("Sensitivity label mismatch: +2")

    if copilot_reachable and recommended_label in ["Confidential", "Restricted"]:
        score += 3
        reasons.append("Copilot reachable sensitive site: +3")

    return pd.Series({
        "risk_score": score,
        "risk_score_detail": "; ".join(reasons) if reasons else "No material risk indicators",
    })


def score_to_risk_level(score):
    if score >= 11:
        return "Critical"
    if score >= 7:
        return "High"
    if score >= 4:
        return "Medium"
    return "Low"


def load_data():
    return {
        "site_inventory": pd.read_csv(RAW / "site_inventory.csv", dtype=str),
        "pii_detections": pd.read_csv(RAW / "pii_detections.csv", dtype=str),
        "sharing_links": pd.read_csv(RAW / "sharing_links.csv", dtype=str),
        "license_assignments": pd.read_csv(RAW / "license_assignments.csv", dtype=str),
        "data_dictionary": pd.read_csv(RAW / "data_dictionary.csv", dtype=str),
    }


def clean_site_inventory(df):
    df = df.copy()

    for col in df.columns:
        df[col] = df[col].map(fix_text)

    df = df[~df["site_id"].str.contains("TOTAL", na=False)].copy()

    df["item_count"] = pd.to_numeric(df["item_count"], errors="coerce").fillna(0).astype(int)
    df["external_guests_clean"] = pd.to_numeric(df["external_guests"], errors="coerce").fillna(0).astype(int)

    df["has_anonymous_links_clean"] = (
        df["has_anonymous_links"]
        .str.strip()
        .str.lower()
        .map({"yes": True, "no": False})
        .fillna(False)
    )

    df["last_modified_clean"] = pd.to_datetime(
        df["last_modified"],
        errors="coerce",
        format="mixed",
    ).dt.strftime("%Y-%m-%d")

    df["normalized_label"] = df["current_label"].apply(normalize_label)

    return df


def clean_pii_detections(df):
    df = df.copy()

    for col in df.columns:
        df[col] = df[col].map(fix_text)

    df["match_count_clean"] = pd.to_numeric(df["match_count"], errors="coerce")
    df["match_count_invalid"] = df["match_count_clean"].isna()
    df["match_count_clean"] = df["match_count_clean"].fillna(0).astype(int)

    return df


def clean_sharing_links(df):
    df = df.copy()

    for col in df.columns:
        df[col] = df[col].map(fix_text)

    return df


def clean_license_assignments(df):
    df = df.copy()

    for col in df.columns:
        df[col] = df[col].map(fix_text)

    df["copilot_eligible"] = (
        (df["license_sku"].str.upper().str.strip() == "E7")
        & (df["account_status"].str.lower().str.strip() == "active")
        & (~df["user_upn"].str.startswith("svc-", na=False))
        & (~df["user_upn"].str.startswith("shared-", na=False))
    )

    return df


def build_risk_view(site, pii, sharing):
    pii_summary = (
        pii.groupby("site_id")
        .agg(
            total_pii_matches=("match_count_clean", "sum"),
            detection_types=("detection_type", lambda x: ", ".join(sorted(set(x)))),
            invalid_pii_rows=("match_count_invalid", "sum"),
        )
        .reset_index()
    )

    sharing_summary = (
        sharing.groupby("site_id")
        .agg(
            sharing_link_count=("link_type", "count"),
            anonymous_link_count=("link_type", lambda x: (x.str.lower().str.strip() == "anonymous").sum()),
            external_link_count=("link_type", lambda x: (x.str.lower().str.strip() == "specific").sum()),
        )
        .reset_index()
    )

    risk = site.merge(pii_summary, on="site_id", how="left")
    risk = risk.merge(sharing_summary, on="site_id", how="left")

    fill_cols = [
        "total_pii_matches",
        "invalid_pii_rows",
        "sharing_link_count",
        "anonymous_link_count",
        "external_link_count",
    ]

    for col in fill_cols:
        risk[col] = risk[col].fillna(0).astype(int)

    risk["detection_types"] = risk["detection_types"].fillna("")
    risk["recommended_label"] = risk.apply(infer_recommended_label, axis=1)
    risk["label_mismatch"] = risk["normalized_label"] != risk["recommended_label"]

    risk["copilot_reachable"] = risk["normalized_label"] != "Restricted"

    score_columns = risk.apply(calculate_risk_score, axis=1)
    risk = pd.concat([risk, score_columns], axis=1)

    risk["risk_level"] = risk["risk_score"].apply(score_to_risk_level)
    risk["risk_rank"] = risk["risk_level"].map(RISK_ORDER).fillna(0).astype(int)

    return risk


def build_label_changes(risk):
    label_changes = (
        risk[risk["label_mismatch"]]
        .groupby(["normalized_label", "recommended_label"])
        .size()
        .reset_index(name="count")
    )

    if label_changes.empty:
        return []

    label_changes["from_score"] = label_changes["normalized_label"].map(LABEL_ORDER).fillna(0).astype(int)
    label_changes["to_score"] = label_changes["recommended_label"].map(LABEL_ORDER).fillna(0).astype(int)
    label_changes["upgrade_score"] = label_changes["to_score"] - label_changes["from_score"]

    label_changes = label_changes.sort_values(
        by=["upgrade_score", "to_score", "count"],
        ascending=[False, False, False],
    )

    return label_changes[["normalized_label", "recommended_label", "count"]].to_dict(orient="records")


def build_remediation_actions(risk):
    return [
        {
            "action": "Remove anonymous links",
            "site_count": int((risk["anonymous_link_count"] > 0).sum()),
            "priority": "Critical",
            "description": "Site has anyone-with-the-link access that is not tied to named users.",
        },
        {
            "action": "Restrict Copilot reach",
            "site_count": int(
                ((risk["recommended_label"].isin(["Confidential", "Restricted"])) & (risk["copilot_reachable"])).sum()
            ),
            "priority": "Critical",
            "description": "Sensitive site is still reachable by Copilot and should be reviewed before rollout.",
        },
        {
            "action": "Review / remove external sharing",
            "site_count": int(
                ((risk["external_guests_clean"] > 0) | (risk["external_link_count"] > 0)).sum()
            ),
            "priority": "High",
            "description": "Site has external guests or specific external sharing links.",
        },
        {
            "action": "Update sensitivity labels",
            "site_count": int(risk["label_mismatch"].sum()),
            "priority": "High",
            "description": "Current label differs from the recommended sensitivity label.",
        },
        {
            "action": "Review PII retention",
            "site_count": int((risk["total_pii_matches"] > 0).sum()),
            "priority": "Medium",
            "description": "Site contains PII detections and should be reviewed for retention and access control.",
        },
    ]


def make_dashboard_json(risk, licenses, pii):
    risk_sorted = risk.sort_values(
        by=[
            "risk_rank",
            "risk_score",
            "total_pii_matches",
            "anonymous_link_count",
            "external_guests_clean",
        ],
        ascending=[False, False, False, False, False],
    )

    data = {
        "kpis": {
            "total_sites": int(len(risk)),
            "unlabelled_sites": int((risk["normalized_label"] == "Unlabelled").sum()),
            "sites_with_pii": int((risk["total_pii_matches"] > 0).sum()),
            "sites_with_anonymous_links": int((risk["anonymous_link_count"] > 0).sum()),
            "critical_or_high_risk_sites": int(risk["risk_level"].isin(["Critical", "High"]).sum()),
            "copilot_reachable_sensitive_sites": int(
                (
                    (risk["recommended_label"].isin(["Confidential", "Restricted"]))
                    & (risk["copilot_reachable"])
                ).sum()
            ),
            "copilot_eligible_users_in_sample": int(licenses["copilot_eligible"].sum()),
            "total_license_rows": int(len(licenses)),
        },
        "label_distribution": risk["normalized_label"].value_counts().to_dict(),
        "risk_distribution": risk["risk_level"].value_counts().to_dict(),
        "recommended_label_changes": build_label_changes(risk),
        "remediation_actions": build_remediation_actions(risk),
        "top_risk_sites": risk_sorted[
            [
                "site_id",
                "site_name",
                "owner",
                "normalized_label",
                "recommended_label",
                "total_pii_matches",
                "anonymous_link_count",
                "external_guests_clean",
                "risk_score",
                "risk_score_detail",
                "risk_level",
                "copilot_reachable",
            ]
        ].to_dict(orient="records"),
    }

    with open(OUTPUT / "dashboard_data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def main():
    data = load_data()

    site = clean_site_inventory(data["site_inventory"])
    pii = clean_pii_detections(data["pii_detections"])
    sharing = clean_sharing_links(data["sharing_links"])
    licenses = clean_license_assignments(data["license_assignments"])

    risk = build_risk_view(site, pii, sharing)

    site.to_csv(CLEANED / "site_inventory_cleaned.csv", index=False)
    pii.to_csv(CLEANED / "pii_detections_cleaned.csv", index=False)
    sharing.to_csv(CLEANED / "sharing_links_cleaned.csv", index=False)
    licenses.to_csv(CLEANED / "license_assignments_cleaned.csv", index=False)
    risk.to_csv(OUTPUT / "risk_view.csv", index=False)

    make_dashboard_json(risk, licenses, pii)

    print("Done.")
    print(f"Cleaned files saved to: {CLEANED}")
    print(f"Risk view saved to: {OUTPUT / 'risk_view.csv'}")
    print(f"Dashboard data saved to: {OUTPUT / 'dashboard_data.json'}")


if __name__ == "__main__":
    main()