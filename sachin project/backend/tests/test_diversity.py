from tests.conftest import auth_headers, register_company


def test_diversity_privacy_threshold_and_isolation(client):
    comp = register_company(client, "Diverse Inc", "hr@diverse.test")
    hdr = auth_headers(comp["access_token"])

    # 6 Female (above min group threshold 5) and 2 Non-Binary (below threshold -> must be suppressed!)
    for i in range(6):
        client.post(
            "/api/employees",
            json={
                "employee_code": f"F{i}",
                "full_name": f"Emp F{i}",
                "gender": "Female",
                "age_group": "25-34",
                "experience_years": 4,
            },
            headers=hdr,
        )
    for i in range(2):
        client.post(
            "/api/employees",
            json={
                "employee_code": f"NB{i}",
                "full_name": f"Emp NB{i}",
                "gender": "Non-Binary",
                "age_group": "35-44",
                "experience_years": 7,
            },
            headers=hdr,
        )

    div = client.get("/api/diversity", headers=hdr).json()
    assert div["total_active_employees"] == 8
    gender_buckets = div["distributions"]["gender"]
    assert any(b["bucket"] == "Female" and b["employee_count"] == 6 and not b["suppressed_for_privacy"] for b in gender_buckets)
    assert any(b["suppressed_for_privacy"] and b["employee_count"] == 2 for b in gender_buckets)
    assert not any(b["bucket"] == "Non-Binary" for b in gender_buckets)
