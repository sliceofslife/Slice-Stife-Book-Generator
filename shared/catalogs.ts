import type { EffortSettings } from './types';

export const GENRES = [
  'Fiction',
  'Mystery & Thriller',
  'Romance',
  'Science Fiction & Fantasy',
  'Biography & Memoir',
  'Cooking',
  'History',
  'Self-Help',
  "Children's Books",
  'Young Adult',
  'Horror',
  'Literary Fiction',
] as const;

export const NICHES: Record<string, Array<[string, number, string, string]>> = {
  'Mystery & Thriller': [
    ['Coastal missing-person thriller', 9.2, 'high', 'medium'],
    ['Small-town police procedural', 8.4, 'high', 'medium'],
    ['Domestic suspense with a twist', 8.1, 'very high', 'low'],
    ['Harbor-town blackmail mystery', 8.7, 'medium', 'high'],
    ['Ferry-route disappearance', 8.9, 'medium', 'high'],
    ['Island cold-case revival', 8.5, 'medium', 'high'],
  ],
  'Science Fiction & Fantasy': [
    ['Climate-refugee space opera', 9.0, 'medium', 'high'],
    ['Archipelago fantasy with tide-magic', 8.8, 'medium', 'high'],
    ['Post-scarcity AI romance', 7.9, 'high', 'medium'],
    ['Salt-route generation ship', 8.6, 'low', 'very high'],
    ['Lighthouse beacon AI', 8.3, 'medium', 'high'],
    ['Tide-locked colony mystery', 8.4, 'medium', 'high'],
  ],
  Romance: [
    ['Small-town second-chance romance', 8.6, 'very high', 'low'],
    ['Coastal lighthouse keeper romance', 8.9, 'medium', 'high'],
    ['Bookshop rivals romance', 8.3, 'high', 'medium'],
    ['Ferry captain and the mainlander', 8.7, 'medium', 'high'],
    ['Island bakery slow-burn', 8.5, 'high', 'medium'],
    ['Storm-bound cabin reunion', 8.4, 'medium', 'high'],
  ],
  Cooking: [
    ['One-pan weeknight cooking', 8.8, 'high', 'medium'],
    ['Island pantry: 30-minute meals', 9.1, 'medium', 'high'],
    ['Preserving the harvest', 7.8, 'medium', 'high'],
    ['Harbor fish-and-forage cookbook', 8.6, 'low', 'very high'],
    ['Salt and smoke: coastal grilling', 8.4, 'medium', 'high'],
  ],
  'Biography & Memoir': [
    ['Working-class island memoir', 8.7, 'medium', 'high'],
    ['Women lighthouse keepers', 9.0, 'low', 'very high'],
    ["Ferry captain's life at sea", 8.2, 'low', 'high'],
    ['Three generations of a fishing family', 8.5, 'medium', 'high'],
  ],
  'Self-Help': [
    ['Slow mornings: a practical ritual book', 8.5, 'very high', 'low'],
    ['The one-page reset system', 9.0, 'high', 'high'],
    ['Habits that survive busy weeks', 8.4, 'high', 'medium'],
    ['Tide-table productivity', 8.2, 'medium', 'high'],
  ],
  History: [
    ['The last lighthouse keepers', 8.9, 'low', 'very high'],
    ['Prohibition on the ferry routes', 8.3, 'medium', 'high'],
    ['Shipwreck salvage of the 1920s', 8.1, 'medium', 'high'],
  ],
  Fiction: [
    ['Quiet literary coastal novel', 8.0, 'high', 'medium'],
    ['The quiet year the ferry stopped', 8.6, 'medium', 'high'],
    ['Interlinked stories of a harbor town', 8.4, 'medium', 'high'],
  ],
  'Literary Fiction': [
    ['Epistolary ferry correspondence', 8.3, 'medium', 'high'],
    ['Multi-generational harbor novel', 8.5, 'medium', 'high'],
    ['A winter on the island', 8.2, 'medium', 'high'],
  ],
  Horror: [
    ['Fog-bound island folk horror', 8.7, 'medium', 'high'],
    ['Lighthouse isolation horror', 8.6, 'medium', 'high'],
    ['Something under the pier', 8.4, 'medium', 'high'],
  ],
  'Young Adult': [
    ['Teen summer on the ferry', 8.3, 'high', 'medium'],
    ['Island found-family adventure', 8.5, 'medium', 'high'],
  ],
  "Children's Books": [
    ['The little harbor rescue', 7.9, 'high', 'medium'],
    ['Lighthouse mouse adventures', 8.0, 'medium', 'high'],
  ],
};

export const SCALE_LABELS = ['Minimal', 'Light', 'Standard', 'Strong', 'Maximum'] as const;

export const RECOMMENDED = {
  effort_length: 2,
  effort_detail: 3,
  effort_polish: 3,
  effort_research: 2,
} as const;

export const GENRE_LENGTH_BANDS: Record<string, [number, number]> = {
  'Mystery & Thriller': [45000, 60000],
  Romance: [40000, 55000],
  'Science Fiction & Fantasy': [50000, 70000],
  Fiction: [45000, 60000],
  'Literary Fiction': [45000, 60000],
  Horror: [40000, 55000],
  'Young Adult': [40000, 55000],
  'Self-Help': [25000, 40000],
  'Biography & Memoir': [40000, 55000],
  History: [35000, 50000],
  Cooking: [20000, 35000],
  "Children's Books": [5000, 15000],
};

export const DEFAULT_BAND: [number, number] = [40000, 55000];

export const LENGTH_MULT: Record<number, number> = {
  0: 0.55,
  1: 0.75,
  2: 1.0,
  3: 1.15,
  4: 1.35,
};

export const DETAIL_MAP: Record<number, { expand_passes: number; label: string }> = {
  0: { expand_passes: 1, label: 'one expansion pass' },
  1: { expand_passes: 1, label: 'one expansion pass' },
  2: { expand_passes: 2, label: 'two expansion passes' },
  3: { expand_passes: 2, label: 'two expansion passes' },
  4: { expand_passes: 3, label: 'three expansion passes' },
};

export const POLISH_MAP: Record<number, { polish: boolean; continuity: boolean; label: string }> = {
  0: { polish: false, continuity: false, label: 'no polish' },
  1: { polish: true, continuity: false, label: 'line polish' },
  2: { polish: true, continuity: false, label: 'line polish' },
  3: { polish: true, continuity: true, label: 'polish + continuity' },
  4: { polish: true, continuity: true, label: 'polish + continuity' },
};

export const RESEARCH_MAP: Record<number, { live: boolean; label: string }> = {
  0: { live: false, label: 'offline niches only' },
  1: { live: false, label: 'offline niches only' },
  2: { live: true, label: 'live market when available' },
  3: { live: true, label: 'live market when available' },
  4: { live: true, label: 'live market + extra genre queries' },
};

export const API_PROFILES: Record<
  string,
  { name: string; otpm: number | null; seconds_per_call: number; wait_between: number }
> = {
  template: { name: 'Template (no API)', otpm: null, seconds_per_call: 0.05, wait_between: 0 },
  gemini: { name: 'Gemini (server-side)', otpm: 60000, seconds_per_call: 4.5, wait_between: 1 },
  groq: { name: 'Groq (free tier)', otpm: 1000, seconds_per_call: 8, wait_between: 70 },
  openai: { name: 'OpenAI', otpm: 30000, seconds_per_call: 6, wait_between: 2 },
  together: { name: 'Together.ai', otpm: 5000, seconds_per_call: 10, wait_between: 15 },
  openrouter: { name: 'OpenRouter', otpm: 5000, seconds_per_call: 10, wait_between: 12 },
};

export const API_PROVIDERS = [
  {
    id: 'gemini',
    name: 'Google Gemini (Built-in Server)',
    backend: 'gemini',
    free: true,
    env_var: 'GEMINI_API_KEY',
    signup_url: 'https://aistudio.google.com/apikey',
    docs_url: 'https://ai.google.dev/gemini-api/docs',
    model_default: 'gemini-helium',
    notes: 'Default server-side provider in AI Studio. Never exposed to the browser.',
    steps: [
      'Configure GEMINI_API_KEY in the server environment (see .env.example).',
      'Restart the dev server so server routes pick up the key.',
      'Select Auto or Gemini as the generation backend.',
    ],
  },
  {
    id: 'groq',
    name: 'Groq',
    backend: 'groq',
    free: true,
    env_var: 'GROQ_API_KEY',
    signup_url: 'https://console.groq.com/keys',
    docs_url: 'https://console.groq.com/docs/quickstart',
    model_default: 'qwen/qwen3.8-27b',
    notes: 'Fast free tier. Tight output-token-per-minute limit — the engine paces automatically.',
    steps: [
      'Open the Groq Console and create an API key (starts with gsk_).',
      'Set GROQ_API_KEY in your server environment.',
      'The backend keeps all credentials strictly server-side.',
    ],
  },
  {
    id: 'openrouter',
    name: 'OpenRouter',
    backend: 'openrouter',
    free: true,
    env_var: 'OPENROUTER_API_KEY',
    signup_url: 'https://openrouter.ai/keys',
    docs_url: 'https://openrouter.ai/docs/quick-start',
    model_default: 'meta-llama/llama-3.1-8b-instruct:free',
    notes: 'Many models, including free ones. Good fallback when rate-limited.',
    steps: [
      'Open OpenRouter Keys and create a key (often starts with sk-or-).',
      'Set OPENROUTER_API_KEY in your server environment.',
    ],
  },
  {
    id: 'openai',
    name: 'OpenAI',
    backend: 'openai',
    free: false,
    env_var: 'OPENAI_API_KEY',
    signup_url: 'https://platform.openai.com/api-keys',
    docs_url: 'https://platform.openai.com/docs/quickstart',
    model_default: 'gpt-4o-mini',
    notes: 'Paid usage. Higher limits; good quality. Billing must be set up on the account.',
    steps: [
      'Create a secret key in your OpenAI platform account.',
      'Set OPENAI_API_KEY in your server environment.',
    ],
  },
  {
    id: 'together',
    name: 'Together.ai',
    backend: 'together',
    free: true,
    env_var: 'TOGETHER_API_KEY',
    signup_url: 'https://api.together.xyz/settings/api-keys',
    docs_url: 'https://docs.together.ai/docs/quickstart',
    model_default: 'meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo',
    notes: 'Free credit for new accounts; then paid. OpenAI-compatible API.',
    steps: [
      'Create an API key in Together.ai settings.',
      'Set TOGETHER_API_KEY in your server environment.',
    ],
  },
  {
    id: 'template',
    name: 'Template only (offline)',
    backend: 'template',
    free: true,
    env_var: '',
    signup_url: '',
    docs_url: '',
    model_default: 'built-in-templates',
    notes: 'Works offline with built-in original chapter templates. No API key needed.',
    steps: [
      'Select Template only.',
      'No account or key is required.',
      'Generate books immediately using built-in chapter structures.',
    ],
  },
];

export const IMAGE_PROVIDERS = [
  {
    id: 'local',
    name: 'Local procedural (always free)',
    free_tier: 'Unlimited — generated on the fly with SVG',
    signup_url: '',
    docs_url: '',
    backend: 'local' as const,
    good_for: 'Offline covers and consistent genre palette series systems',
  },
  {
    id: 'pollinations',
    name: 'Pollinations (free, no key)',
    free_tier: 'Public image endpoint — no signup required for basic use',
    signup_url: 'https://pollinations.ai/',
    docs_url: 'https://github.com/pollinations/pollinations',
    backend: 'pollinations' as const,
    good_for: 'Fast cover drafts and chapter art with zero setup',
  },
];

export const SCOPE_LABELS = [
  'Cover only',
  'Cover + chapter openers',
  'Full print personality',
] as const;

export const SCOPE_IDS = ['cover_only', 'cover_chapters', 'full_print'] as const;

export const STYLE_LABELS = ['Clean / minimal', 'Atmospheric', 'Bold / commercial'] as const;

export const STYLE_IDS = ['clean', 'atmospheric', 'bold'] as const;

export const PALETTES: Record<string, [[number, number, number], [number, number, number], [number, number, number]]> = {
  'Mystery & Thriller': [
    [24, 42, 54],
    [122, 145, 152],
    [212, 175, 55],
  ],
  'Science Fiction & Fantasy': [
    [16, 24, 64],
    [94, 180, 190],
    [240, 200, 90],
  ],
  Romance: [
    [48, 24, 40],
    [200, 140, 160],
    [240, 210, 180],
  ],
  'Self-Help': [
    [245, 242, 235],
    [60, 90, 110],
    [180, 120, 60],
  ],
  Horror: [
    [20, 16, 18],
    [90, 70, 70],
    [160, 40, 40],
  ],
  Fiction: [
    [40, 44, 52],
    [140, 150, 160],
    [210, 180, 120],
  ],
  Cooking: [
    [250, 244, 230],
    [196, 69, 45],
    [90, 120, 70],
  ],
};

export const GENRE_BISAC: Record<string, string[]> = {
  'Mystery & Thriller': ['FIC022000', 'FIC031000'],
  Romance: ['FIC027000', 'FIC027020'],
  'Science Fiction & Fantasy': ['FIC028000', 'FIC009000'],
  Fiction: ['FIC000000', 'FIC019000'],
  'Self-Help': ['SEL000000', 'SEL016000'],
  Cooking: ['CKB000000', 'CKB101000'],
  'Biography & Memoir': ['BIO000000', 'BIO026000'],
  History: ['HIS000000', 'HIS027150'],
  'Young Adult': ['YAF000000', 'YAF001000'],
  "Children's Books": ['JUV000000', 'JUV001000'],
  Horror: ['FIC015000'],
  'Literary Fiction': ['FIC019000'],
};

export const AI_PHRASES = [
  'delve',
  'tapestry',
  "in today's fast-paced",
  'unlock the secrets',
  'game-changer',
  'furthermore',
  'moreover',
  'it is important to note',
  'embark on a journey',
  'navigate the complexities',
  'a myriad of',
];

export const CANNED_FILLER_LINES = [
  "He didn't answer right away.",
  'She wrote it down anyway.',
  'The room held its breath.',
  'Outside, the light changed.',
  'She let the silence sit a moment.',
  'That was the part no one wrote down.',
  'It was a small thing, but it stayed with her.',
  'None of it felt finished.',
];

export const DEFAULT_SETTINGS: EffortSettings = {
  effort_length: RECOMMENDED.effort_length,
  effort_detail: RECOMMENDED.effort_detail,
  effort_polish: RECOMMENDED.effort_polish,
  effort_research: RECOMMENDED.effort_research,
  segment_words: 900,
  pacing: 'auto',
  otpm_wait_seconds: 15,
  illustration_scope: 0,
  illustration_style: 1,
  image_backend: 'local',
  llm_backend: 'auto',
  words_per_book_min: 10000,
  words_per_book_max: 25000,
  chapters_per_book: 12,
  chapter_target_words: 750,
  chapter_max_tokens: 1640,
  expand_passes: 2,
  expand_chapters: true,
  do_polish: true,
  do_continuity: true,
  live_research: true,
  qc_floor: 38250,
  target_words: 45000,
};

export const PRIVACY_NOTICE =
  'API keys are kept strictly server-side via environment variables. They are never sent to or stored in the browser.';
