"""Optional verification using Playwright with local Chromium, no network."""
import os
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
from render import render

target = Path(sys.argv[1]).resolve()
render(target)
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM', '/usr/bin/chromium'))
    for width in (360, 390, 768, 1440):
        for lang in ('ru', 'uz', 'en'):
            page = browser.new_page(viewport={'width': width, 'height': 960}, offline=True)
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.on('request', lambda q: errors.append('remote request')
                    if q.url.startswith('http') else None)
            page.goto(target.as_uri())
            page.select_option('#lang', lang)
            assert page.locator('#value').text_content() == '0.8641'
            if lang == 'ru' and 'CAPTURE' in os.environ:
                page.screenshot(path=str(target.parent/f'view{width}.png'), full_page=True)
            for i in range(3):
                button = page.locator('nav button').nth(i)
                button.focus()
                page.keyboard.press('Enter')
                assert button.get_attribute('aria-pressed') == 'true'
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            assert page.locator('#value').text_content() == '0.7725'
            for selector in ('#align', '#gray', '#zoom'):
                page.click(selector)
                assert page.get_attribute(selector, 'aria-pressed') == 'true'
            assert page.evaluate(
                "document.querySelector('#second').style.transform.includes('-90deg')")
            for s in ('#sources', '#method'):
                page.click(s)
            assert page.evaluate("Array.from(document.images).every(i=>i.naturalWidth>0)")
            assert not errors, errors
            page.close()
            print(width, lang, 'OK')
    browser.close()
