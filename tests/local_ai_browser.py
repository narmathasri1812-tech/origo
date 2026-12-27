"""Opt-in smoke check. Isolated test origin and temporary SQLite only."""
import os
import uuid
from playwright.sync_api import sync_playwright, expect

base = "http://localhost:5184"
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE"))
    page = browser.new_page(viewport={"width": 1280, "height": 920})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))

    def click(label):
        page.get_by_role("button", name=label, exact=True).first.click(timeout=12000)

    def run(label, endpoint):
        with page.expect_response(lambda r: r.url.endswith("/" + endpoint)
                                  and r.request.method == "POST", timeout=375000) as event:
            click(label)
        response = event.value
        assert response.ok, (endpoint, response.text()[:256])
        data = response.json()
        print(endpoint, str(data)[:140], flush=True)
        return data

    page.goto(base + "/register")
    page.get_by_label("Full name").fill("Local Tester")
    page.get_by_label("Email address").fill(uuid.uuid4().hex + "@example.com")
    page.get_by_label("Password", exact=True).fill("Private_Test_123")
    page.get_by_label("Confirm password", exact=True).fill("Private_Test_123")
    click("Create account")
    page.get_by_role("link", name="Continue profile").click()
    page.get_by_label("Project interests").fill("Learning analytics")
    page.get_by_label("Preferred domains").fill("Education")
    click("Add skill")
    page.get_by_label("Skill 1", exact=True).fill("Python")
    page.get_by_label("Proficiency").select_option("Intermediate")
    click("Save profile")
    expect(page.get_by_text("Your profile has been saved.")).to_be_visible()
    page.get_by_role("link", name="Discover", exact=True).click()
    expect(page.get_by_text("Local AI", exact=False)).to_be_visible()
    batch = run("Generate ideas", "recommendations")
    assert batch["model"].startswith("ollama/") and len(batch["ideas"]) >= 3
    click("Save project")
    page.get_by_label("Search query").fill("learning analytics")
    result = run("Find related projects", "research")
    assert result["results"]
    comparison = run("Compare evidence", "similarity")
    assert comparison["model"].startswith("ollama/") and comparison["ranked"]
    run("Assess innovation", "innovation")
    run("Generate alternatives", "ideas")
    run("Save as revision 2", "revisions")
    page.get_by_role("link", name="Plan", exact=True).click()
    run("Generate plan", "plan")
    page.get_by_role("link", name="Open roadmap").click()
    run("Generate roadmap", "roadmap")
    page.get_by_role("link", name="Assistant", exact=True).click()
    page.get_by_label("Your question").fill("What should I test first?")
    run("Send question", "assistant")
    page.get_by_role("link", name="Documents", exact=True).click()
    run("Generate document", "documents")
    with page.expect_download() as download:
        page.get_by_role("link", name="Download PDF").click()
    assert download.value.path().read_bytes().startswith(b"%PDF")
    assert not errors, errors
    browser.close()
    print("PASS local generation, embeddings, research, revision, workspace and PDF")
