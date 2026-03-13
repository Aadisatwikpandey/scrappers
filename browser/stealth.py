from playwright_stealth import Stealth

_stealth = Stealth(
    navigator_languages_override=("en-IN", "en"),
    navigator_platform_override="Win32",
)


async def apply_stealth(page):
    await _stealth.apply_stealth_async(page)
    await page.add_init_script("""
        Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
        window.chrome = { runtime: {} };
    """)
