import type { ScraperConfig } from "./contracts.js";

type BrowserPage = {
  goto(url: string, options?: Record<string, unknown>): Promise<unknown>;
  waitForTimeout(timeout: number): Promise<void>;
  content(): Promise<string>;
  locator(selector: string): {
    count(): Promise<number>;
    first(): {
      click(options?: Record<string, unknown>): Promise<void>;
    };
  };
};

type BrowserContext = {
  newPage(): Promise<BrowserPage>;
  close(): Promise<void>;
};

type BrowserInstance = {
  newContext(options?: Record<string, unknown>): Promise<BrowserContext>;
  close(): Promise<void>;
};

type ChromiumLauncher = {
  launch(options?: Record<string, unknown>): Promise<BrowserInstance>;
};

type PlaywrightModule = {
  chromium?: ChromiumLauncher;
  default?: {
    chromium?: ChromiumLauncher;
  };
};

const dynamicImport = new Function(
  "modulePath",
  "return import(modulePath);"
) as (modulePath: string) => Promise<unknown>;

async function loadChromium(): Promise<ChromiumLauncher> {
  const playwright = (await dynamicImport("playwright")) as PlaywrightModule;
  const chromium = playwright.chromium ?? playwright.default?.chromium;
  if (!chromium) {
    throw new Error("Playwright is installed but Chromium could not be resolved.");
  }
  return chromium;
}

async function dismissCookieBanner(page: BrowserPage): Promise<void> {
  const selectors = [
    'button:has-text("Accept all")',
    'button:has-text("Accept")',
    'button:has-text("Allow all")',
    'button:has-text("I agree")'
  ];

  for (const selector of selectors) {
    try {
      const locator = page.locator(selector);
      if ((await locator.count()) > 0) {
        await locator.first().click({ timeout: 1_000 });
        return;
      }
    } catch {
      continue;
    }
  }
}

export class BrowserHtmlFetcher {
  private constructor(
    private readonly config: ScraperConfig,
    private readonly browser: BrowserInstance,
    private readonly context: BrowserContext
  ) {}

  static async create(config: ScraperConfig): Promise<BrowserHtmlFetcher> {
    let chromium: ChromiumLauncher;
    try {
      chromium = await loadChromium();
    } catch (error) {
      throw new Error(
        [
          "Browser mode requires Playwright in tools/sofascore-ts-scraper.",
          "Install it with `npm install playwright` and then `npx playwright install chromium`.",
          `Original error: ${error instanceof Error ? error.message : String(error)}`
        ].join(" ")
      );
    }

    const browser = await chromium.launch({
      headless: config.browserHeadless
    });
    const context = await browser.newContext({
      userAgent: config.userAgent,
      locale: "en-US",
      extraHTTPHeaders: {
        "Accept-Language": "en-US,en;q=0.8"
      }
    });
    return new BrowserHtmlFetcher(config, browser, context);
  }

  async fetch(url: string): Promise<string> {
    const page = await this.context.newPage();
    await page.goto(url, {
      waitUntil: "domcontentloaded",
      timeout: this.config.timeoutMs
    });
    await dismissCookieBanner(page);
    await page.waitForTimeout(this.config.browserWaitMs);
    return await page.content();
  }

  async close(): Promise<void> {
    await this.context.close();
    await this.browser.close();
  }
}
