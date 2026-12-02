"""Studio browser regression check against an isolated API with a temporary database.

Build the web app first, start the API with temporary DATABASE_URL / ARTIFACT_DIR,
then run with a Playwright environment and --base-url http://127.0.0.1:<test-port>.
All print jobs explicitly use the virtual printer.
"""

import argparse

from playwright.sync_api import expect, sync_playwright


def run(base_url: str, screenshot: str | None, browser_executable: str | None = None):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=browser_executable)
        page = browser.new_page(viewport={"width": 1360, "height": 960})
        errors = []
        renders = []
        jobs = []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def record(request):
            if request.method != "POST":
                return
            if request.url.endswith("/render/preview"):
                renders.append(request.post_data_json)
            elif request.url.endswith("/print-jobs"):
                jobs.append(request.post_data_json)

        page.on("request", record)

        def ready(count=1):
            expect(page.locator(".preview-item img")).to_have_count(count, timeout=15000)
            expect(page.get_by_role("button", name="Print", exact=True)).to_be_enabled()

        page.goto(base_url)
        expect(page.locator(".category-card")).to_have_count(11)
        for name in (
            "Asset labels",
            "Dog stickers",
            "Label",
            "List",
            "Inspiration",
            "Panel",
            "Journal",
        ):
            expect(page.get_by_role("heading", name=name, exact=True)).to_be_visible()
        expect(page.get_by_role("heading", name="Shout", exact=True)).to_have_count(0)
        expect(page.get_by_role("heading", name="Ideas", exact=True)).to_have_count(0)

        page.get_by_role("link", name="Asset labels").click()
        ready()
        page.get_by_label("Machine", exact=True).select_option(label="host-02")
        page.get_by_label("Hostname", exact=True).fill("test-42")
        page.get_by_label("Manufacturer", exact=True).fill("Example")
        page.get_by_label("Model", exact=True).fill("Test machine")
        page.get_by_label("CPU", exact=True).fill("New processor")
        page.get_by_label("RAM", exact=True).fill("64 GB")
        for name in (
            "Spec badge",
            "Field notes",
            "Asset plate",
            "Poster",
            "Ticket",
            "Computer asset label",
        ):
            page.get_by_role("button", name=name, exact=True).click()
            ready()
            expect(page.get_by_label("Hostname", exact=True)).to_have_value("test-42")
            assert renders[-1]["data"]["maker_model"] == "Example Test machine"
            assert renders[-1]["data"]["cpu_short"] == "New processor"
            assert renders[-1]["data"]["poster_mark"] == "42"
            assert renders[-1]["data"]["qr"] == "test-42"
        page.get_by_label("Printer", exact=True).select_option("virtual:default")
        page.get_by_role("button", name="Print", exact=True).click()
        expect(page.get_by_role("status")).to_contain_text("1 print job confirmed")
        assert jobs[-1]["template_id"] == "computers.asset-standard"
        assert jobs[-1]["data"]["hostname"] == "test-42"

        print("Checking dogs…", flush=True)
        page.goto(base_url + "/studio/dogs")
        ready()
        page.get_by_label("Words", exact=True).select_option("Joke")
        for name in ("Photo", "Charcoal", "Engraving", "Newspaper", "Cartoon"):
            page.get_by_role("button", name=name, exact=True).click()
            ready()
            expect(page.get_by_label("Words", exact=True)).to_have_value("Joke")

        print("Checking label…", flush=True)
        page.goto(base_url + "/studio/label")
        ready()
        page.get_by_label("Title", exact=True).fill("Soup")
        for name in ("Parts / bin", "Found", "Port", "Project", "Leftovers"):
            page.get_by_role("button", name=name, exact=True).click()
            ready()
        expect(page.get_by_label("Title", exact=True)).to_have_value("Soup")

        print("Checking list…", flush=True)
        page.goto(base_url + "/studio/list")
        ready()
        page.get_by_label("Items", exact=True).fill("Milk\n[x] Bread\nApples")
        for name in ("Tasks", "Ideas", "Checklist", "Grocery list"):
            page.get_by_role("button", name=name, exact=True).click()
            ready()
            expect(page.get_by_label("Items", exact=True)).to_have_value("Milk\n[x] Bread\nApples")

        print("Checking inspiration…", flush=True)
        page.goto(base_url + "/studio/inspiration")
        ready()
        page.get_by_label("Stay curious", exact=True).check()
        ready()
        assert len(renders[-1]["data"]["entries"]) == 3
        page.get_by_role("button", name="Add custom reminder").click()
        page.get_by_label("Heading", exact=True).last.fill("My custom thought")
        ready()
        assert renders[-1]["data"]["entries"][-1]["title"] == "My custom thought"

        print("Checking panel…", flush=True)
        page.goto(base_url + "/studio/panel")
        expect(page.locator(".preview-item img")).to_have_count(1, timeout=15000)
        page.get_by_label("EP-01", exact=True).check()
        page.get_by_label("Custom panel", exact=True).check()
        page.get_by_label("Panel", exact=True).fill("My workshop")
        expect(page.locator(".preview-item img")).to_have_count(3, timeout=15000)
        page.get_by_label("Edit panel", exact=True).select_option("panel.house-ep-00")
        page.get_by_label("Edit panel", exact=True).select_option("panel.breakers")
        expect(page.get_by_label("Panel", exact=True)).to_have_value("My workshop")
        page.get_by_label("Printer", exact=True).select_option("virtual:default")
        print_selected = page.get_by_role("button", name="Print selected panels (3)", exact=True)
        expect(print_selected).to_be_enabled(timeout=15000)
        print_selected.click()
        expect(page.get_by_role("status")).to_contain_text("3 print jobs confirmed", timeout=15000)
        assert [job["template_id"] for job in jobs[-3:]] == [
            "panel.house-ep-00",
            "panel.house-ep-01",
            "panel.breakers",
        ]
        for name in ("EP-00", "EP-01", "Custom panel"):
            page.get_by_label(name, exact=True).uncheck()
        expect(page.get_by_role("button", name="Print selected panels (0)")).to_be_disabled()

        print("Checking journal…", flush=True)
        page.goto(base_url + "/studio/journal")
        ready()
        page.get_by_label("Small wins", exact=True).check()
        page.get_by_role("button", name="Add custom label").click()
        page.get_by_label("Heading", exact=True).last.fill("My reflection")
        page.get_by_label("Prompt or notes", exact=True).last.fill("One thing I learned today")
        page.get_by_label("Icon", exact=True).last.select_option("star")
        ready()
        assert renders[-1]["data"]["entries"][-1]["icon"] == "star"
        page.get_by_label("Printer", exact=True).select_option("virtual:default")
        page.get_by_role("button", name="Print", exact=True).click()
        expect(page.get_by_role("status")).to_contain_text("1 print job confirmed")
        if screenshot:
            page.screenshot(path=screenshot, full_page=True)
        page.reload()
        ready()
        page.set_viewport_size({"width": 390, "height": 844})
        expect(page.get_by_role("heading", name="Journal", exact=True)).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        while page.locator(".preset-grid input:checked").count():
            page.locator(".preset-grid input:checked").first.uncheck()
        expect(page.get_by_role("button", name="Print", exact=True)).to_be_disabled()
        assert not errors, errors
        assert all(job["printer_id"] == "virtual:default" for job in jobs)
        browser.close()
        print(
            "Studio browser checks passed: seven categories, retained edits, composed stickers, multi-panel virtual prints, and mobile layout."
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--screenshot")
    parser.add_argument("--browser-executable")
    args = parser.parse_args()
    run(args.base_url.rstrip("/"), args.screenshot, args.browser_executable)
