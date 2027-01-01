import { GoogleGenAI } from '@google/genai';
import { API_PROVIDERS } from '../shared/catalogs';
import type { ProviderStatus } from '../shared/types';

export interface LLMReply {
  text: string;
  backend: string;
  model: string;
  seconds: number;
  prompt_tokens: number | string;
  completion_tokens: number | string;
  finish_reason: string;
}

const THINK_RE = /<think>[\s\S]*?(<\/think>|$)/gi;

export function stripReasoning(text: string): string {
  return (text || '').replace(THINK_RE, '').trim();
}

export function getProviderStatuses(): ProviderStatus[] {
  return API_PROVIDERS.map((p) => {
    const configured =
      p.id === 'template' ? true : Boolean(p.env_var && process.env[p.env_var]?.trim());
    return {
      ...p,
      configured,
    };
  });
}

export function configuredRemoteBackends(): string[] {
  const order = ['gemini', 'openrouter', 'groq', 'openai', 'together'];
  const envMap: Record<string, string> = {
    gemini: 'GEMINI_API_KEY',
    openrouter: 'OPENROUTER_API_KEY',
    groq: 'GROQ_API_KEY',
    openai: 'OPENAI_API_KEY',
    together: 'TOGETHER_API_KEY',
  };
  return order.filter((b) => Boolean(process.env[envMap[b]]?.trim()));
}

async function callGemini(
  system: string,
  user: string,
  maxTokens: number,
  temperature: number
): Promise<LLMReply> {
  const key = process.env.GEMINI_API_KEY?.trim();
  if (!key) throw new Error('GEMINI_API_KEY is not configured on the server.');
  const started = Date.now();
  const ai = new GoogleGenAI({ apiKey: key });
  const interaction = await ai.interactions.create({
    model: 'gemini-helium',
    system_instruction: system,
    input: user,
    store: false,
    generation_config: {
      temperature,
      max_output_tokens: maxTokens,
    },
  });

  const outputs = (interaction as { outputs?: Array<{ type?: string; text?: string }> }).outputs || [];
  const rawText = outputs
    .filter((o) => o && typeof o.text === 'string')
    .map((o) => o.text || '')
    .join('\n');
  const text = stripReasoning(rawText);
  const usage = (interaction as { usage?: { total_input_tokens?: number; total_output_tokens?: number } }).usage;

  return {
    text,
    backend: 'gemini',
    model: 'gemini-helium',
    seconds: Math.round(((Date.now() - started) / 1000) * 100) / 100,
    prompt_tokens: usage?.total_input_tokens ?? '',
    completion_tokens: usage?.total_output_tokens ?? '',
    finish_reason: 'stop',
  };
}

async function callOpenAICompat(
  backend: string,
  system: string,
  user: string,
  maxTokens: number,
  temperature: number
): Promise<LLMReply> {
  const cfg: Record<string, { url: string; env: string; model: string }> = {
    openrouter: {
      url: 'https://openrouter.ai/api/v1/chat/completions',
      env: 'OPENROUTER_API_KEY',
      model: 'openrouter/free',
    },
    groq: {
      url: 'https://api.groq.com/openai/v1/chat/completions',
      env: 'GROQ_API_KEY',
      model: 'qwen/qwen3.8-27b',
    },
    openai: {
      url: 'https://api.openai.com/v1/chat/completions',
      env: 'OPENAI_API_KEY',
      model: 'gpt-4o-mini',
    },
    together: {
      url: 'https://api.together.xyz/v1/chat/completions',
      env: 'TOGETHER_API_KEY',
      model: 'meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo',
    },
  };
  const info = cfg[backend];
  const key = info ? process.env[info.env]?.trim() : '';
  if (!info || !key) {
    throw new Error(`Provider ${backend} is not configured on the server.`);
  }

  const started = Date.now();
  const headers: Record<string, string> = {
    Authorization: `Bearer ${key}`,
    'Content-Type': 'application/json',
  };
  if (backend === 'openrouter') {
    headers['HTTP-Referer'] = 'https://slifestrife.local';
    headers['X-Title'] = 'Slife Strife Publishing Engine';
  }

  const resp = await fetch(info.url, {
    method: 'POST',
    headers,
    body: JSON.stringify({
      model: info.model,
      messages: [
        { role: 'system', content: system },
        { role: 'user', content: user },
      ],
      max_tokens: maxTokens,
      temperature,
    }),
  });

  if (!resp.ok) {
    const body = await resp.text().catch(() => '');
    throw new Error(`${backend} HTTP ${resp.status}: ${body.slice(0, 200)}`);
  }

  const data = (await resp.json()) as {
    choices?: Array<{ message?: { content?: string }; finish_reason?: string }>;
    usage?: { prompt_tokens?: number; completion_tokens?: number };
  };
  const choice = data.choices?.[0];
  return {
    text: stripReasoning(choice?.message?.content || ''),
    backend,
    model: info.model,
    seconds: Math.round(((Date.now() - started) / 1000) * 100) / 100,
    prompt_tokens: data.usage?.prompt_tokens ?? '',
    completion_tokens: data.usage?.completion_tokens ?? '',
    finish_reason: choice?.finish_reason || 'stop',
  };
}

export async function callLLMWithFallback(
  system: string,
  user: string,
  options: { maxTokens?: number; temperature?: number; preferred?: 'auto' | 'gemini' | 'template' } = {}
): Promise<LLMReply> {
  const maxTokens = options.maxTokens ?? 1600;
  const temperature = options.temperature ?? 0.78;
  const chain = configuredRemoteBackends();
  const ordered =
    options.preferred === 'gemini' && chain.includes('gemini')
      ? ['gemini', ...chain.filter((b) => b !== 'gemini')]
      : chain;

  if (ordered.length === 0) {
    throw new Error('No server-side AI provider key is configured.');
  }

  let lastErr: unknown = null;
  for (const backend of ordered) {
    try {
      if (backend === 'gemini') {
        return await callGemini(system, user, maxTokens, temperature);
      }
      return await callOpenAICompat(backend, system, user, maxTokens, temperature);
    } catch (err) {
      lastErr = err;
    }
  }
  throw lastErr instanceof Error ? lastErr : new Error('All configured LLM backends failed.');
}
