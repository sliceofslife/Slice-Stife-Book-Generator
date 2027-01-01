import crypto from 'node:crypto';
import { SCOPE_IDS, STYLE_IDS } from '../shared/catalogs';
import { resolveEffort } from '../shared/effort';
import { buildPublishPack } from '../shared/publish';
import { endsCleanly, formatQCReportMarkdown, runQC, trimToLastSentence, wordCount } from '../shared/qc';
import type {
  BookBible,
  BookSpec,
  EffortSettings,
  GeneratedBook,
  GeneratedChapter,
  GenerationJob,
} from '../shared/types';
import { BlackBox } from './blackbox';
import { callLLMWithFallback, configuredRemoteBackends } from './llm';
import { runMarketResearch } from './market';
import {
  EXPANSION_POOL,
  assembleManuscript,
  buildTemplateSpec,
  generateIllustrations,
  getTemplateChapters,
} from './templates';

export interface GenerateRequest {
  genreMode: 'auto' | 'pick';
  selectedGenre?: string;
  focus?: string;
  settings: EffortSettings;
  bible?: BookBible;
}

function bibleConstraints(bible?: BookBible): string {
  if (!bible) return '';
  const lines: string[] = [];
  if (bible.used_titles?.length) {
    lines.push(`Prior titles (do not reuse): ${bible.used_titles.slice(-8).join('; ')}`);
  }
  if (bible.used_premises?.length) {
    lines.push(`Prior premises (do not clone): ${bible.used_premises.slice(-6).join('; ')}`);
  }
  if (bible.forbidden_beats?.length) {
    lines.push(`Avoid rehashing: ${bible.forbidden_beats.slice(-8).join('; ')}`);
  }
  return lines.join('\n');
}

function summarizeChapter(body: string): string {
  const words = body.split(/\s+/);
  if (words.length <= 80) return body.trim();
  const start = words.slice(0, 40).join(' ');
  const end = words.slice(-40).join(' ');
  return `${start} ... ${end}`;
}

export async function executeGenerationJob(
  job: GenerationJob,
  req: GenerateRequest,
  onBookReady: (book: GeneratedBook) => void
): Promise<void> {
  const log = (msg: string) => {
    const stamp = new Date().toTimeString().slice(0, 8);
    job.logs.push(`[${stamp}] ${msg}`);
    if (job.logs.length > 200) job.logs.shift();
    job.elapsed_seconds = Math.round((Date.now() - job.started_at) / 1000);
  };

  try {
    const preferred = req.settings.llm_backend;
    const remoteAvailable = configuredRemoteBackends().length > 0;
    const useRemote = preferred !== 'template' && remoteAvailable;
    const activeBackendLabel = useRemote
      ? preferred === 'gemini' && configuredRemoteBackends().includes('gemini')
        ? 'gemini'
        : configuredRemoteBackends()[0]
      : 'template';

    if (preferred !== 'template' && !remoteAvailable) {
      log('No server AI key configured — running in built-in Template mode.');
    } else {
      log(`Generation backend: ${activeBackendLabel}`);
    }

    job.stage = 'Researching market and selecting niche';
    job.progress = 8;
    const research = await runMarketResearch({
      liveResearch: req.settings.live_research,
      targetGenre: req.genreMode === 'pick' ? req.selectedGenre : undefined,
      bible: req.bible,
      count: 3,
      preferredBackend: useRemote ? preferred : 'template',
    });

    const chosenNiche = research.niches[0];
    if (!chosenNiche) {
      throw new Error('Market research returned no niches.');
    }

    const focus = (req.focus || '').trim();
    const nicheName = focus ? `${chosenNiche.name} (${focus})` : chosenNiche.name;
    log(
      `Research mode=${research.status.mode} · Genre=${chosenNiche.genre} · Niche="${nicheName}"`
    );

    const resolved = resolveEffort(
      req.settings.effort_length,
      req.settings.effort_detail,
      req.settings.effort_polish,
      req.settings.effort_research,
      chosenNiche.genre,
      req.settings.segment_words
    );

    // Keep live AI runs snappy in web preview while preserving full chapter structure
    const targetChapters = useRemote ? Math.min(resolved.chapters, 6) : resolved.chapters;
    const targetPerChapter = useRemote
      ? Math.max(450, Math.min(850, Math.round(resolved.words_per_chapter / 3)))
      : resolved.words_per_chapter;
    const effectiveTargetTotal = useRemote ? targetChapters * targetPerChapter : resolved.target_words;

    job.chapters_total = targetChapters;
    job.stage = 'Creating book concept and originality brief';
    job.progress = 16;

    let spec: BookSpec;
    let chapterPlan: Array<{ title: string; beat: string }> = [];
    const bb = new BlackBox('Pending');

    if (useRemote) {
      try {
        const sys =
          'You are an editorial director for indie author Slife Strife. Reply with ONLY valid JSON, no markdown fences.';
        const prompt = `Create an original book specification and ${targetChapters}-chapter outline.
Genre: ${chosenNiche.genre}
Niche: ${nicheName}
${focus ? `User focus: ${focus}` : ''}
${bibleConstraints(req.bible)}

Return JSON with keys:
- title (string, fresh and memorable)
- premise (1-2 sentences)
- originality_hook (1 sentence)
- tropes (array of 2-3 strings)
- narrator (string, name + POV)
- visual_style (string)
- characters (array of 3-5 objects: { "name": string, "role": string })
- chapters (array of exactly ${targetChapters} objects: { "title": string, "beat": string })`;

        const reply = await callLLMWithFallback(sys, prompt, {
          maxTokens: 1600,
          temperature: 0.8,
          preferred,
        });
        bb.llmCall({ stage: 'outline', backend: reply.backend, model: reply.model, ok: true, seconds: reply.seconds });
        const jsonMatch = reply.text.match(/\{[\s\S]*\}/);
        if (!jsonMatch) throw new Error('Model outline was not valid JSON.');
        const parsed = JSON.parse(jsonMatch[0]) as Record<string, unknown>;

        spec = {
          id: `book_${Date.now()}_${crypto.randomBytes(3).toString('hex')}`,
          title: String(parsed.title || 'Untitled Harbor'),
          genre: chosenNiche.genre,
          niche: nicheName,
          premise: String(parsed.premise || ''),
          originality_hook: String(parsed.originality_hook || ''),
          tropes: Array.isArray(parsed.tropes) ? parsed.tropes.map(String) : [],
          narrator: String(parsed.narrator || 'Close third-person narrator'),
          structure: `${targetChapters}-chapter narrative arc`,
          visual_style: String(parsed.visual_style || 'atmospheric trade paperback aesthetic'),
          characters: Array.isArray(parsed.characters)
            ? parsed.characters
                .filter((c): c is Record<string, unknown> => Boolean(c && typeof c === 'object'))
                .map((c) => ({ name: String(c.name || ''), role: String(c.role || '') }))
                .filter((c) => c.name)
            : [],
          reference_signals: chosenNiche.reference_signals || [],
          chapter_summaries: [],
          word_count: 0,
          target_words: effectiveTargetTotal,
          chapters_count: targetChapters,
          generation_status: 'draft',
          generation_problems: [],
          backend_used: reply.backend,
          created_at: new Date().toISOString(),
        };

        if (Array.isArray(parsed.chapters)) {
          chapterPlan = parsed.chapters.slice(0, targetChapters).map((c, idx) => {
            const obj = (c || {}) as Record<string, unknown>;
            return {
              title: String(obj.title || `Part ${idx + 1}`),
              beat: String(obj.beat || `Advance the core conflict for chapter ${idx + 1}.`),
            };
          });
        }
        log(`Outline ready via ${reply.backend}: "${spec.title}" (${chapterPlan.length} chapters)`);
      } catch (err) {
        bb.error('outline', err);
        log(`AI outline failed (${err instanceof Error ? err.message : 'error'}) — falling back to template.`);
        spec = buildTemplateSpec(chosenNiche.genre, nicheName, resolved.chapters, resolved.target_words);
      }
    } else {
      spec = buildTemplateSpec(chosenNiche.genre, nicheName, resolved.chapters, resolved.target_words);
    }

    const useTemplateChapters = !useRemote || chapterPlan.length === 0;
    const chapters: GeneratedChapter[] = [];
    const summaries: string[] = [];
    const chapterRows: Array<{ chapter: number; words: number; target: number; ends_cleanly: boolean; note: string }> = [];

    if (useTemplateChapters) {
      const base = getTemplateChapters(chosenNiche.genre);
      const count = resolved.chapters;
      job.chapters_total = count;
      spec.chapters_count = count;
      spec.target_words = Math.max(2500, base.reduce((acc, c) => acc + wordCount(c.paragraphs.join(' ')), 0));

      for (let i = 0; i < count; i++) {
        const src = base[i % base.length];
        const extraPara =
          i < EXPANSION_POOL.length && req.settings.expand_chapters ? [EXPANSION_POOL[i]] : [];
        const rawBody = [...src.paragraphs, ...extraPara].join('\n\n');
        const body = trimToLastSentence(rawBody);
        const wc = wordCount(body);
        const clean = endsCleanly(body);
        const sum = summarizeChapter(body);
        chapters.push({
          number: i + 1,
          title: i < base.length ? src.title : `${src.title} (Coda ${i - base.length + 1})`,
          body,
          summary: sum,
          word_count: wc,
          ends_cleanly: clean,
        });
        summaries.push(sum);
        chapterRows.push({
          chapter: i + 1,
          words: wc,
          target: Math.max(250, Math.round(spec.target_words / count)),
          ends_cleanly: clean,
          note: 'template',
        });
        bb.metric({
          chapter: i + 1,
          stage: 'draft',
          backend: 'template',
          model: 'built-in-templates',
          seconds: 0.01,
          prompt_tokens: '',
          completion_tokens: '',
          finish_reason: 'stop',
          target_words: Math.round(spec.target_words / count),
          words_before: 0,
          words_after: wc,
          net_change: wc,
          accepted: true,
          truncated: !clean,
          ends_cleanly: clean,
          note: 'template chapter',
        });
        job.chapters_done = i + 1;
        job.progress = 20 + Math.round((70 * (i + 1)) / count);
        job.stage = `Drafting chapter ${i + 1}/${count}`;
      }
      spec.backend_used = 'template';
      log(`Assembled ${chapters.length} chapters from original ${spec.genre} template pool.`);
    } else {
      for (let i = 0; i < chapterPlan.length; i++) {
        const plan = chapterPlan[i];
        job.stage = `Writing chapter ${i + 1}/${chapterPlan.length}: ${plan.title}`;
        job.progress = 20 + Math.round((60 * i) / chapterPlan.length);

        const sys = `You are Slife Strife, an acclaimed author of ${spec.genre}. Write vivid, grounded prose without clichés (avoid words like "delve", "tapestry", "furthermore", "moreover", "myriad"). Never include chapter headings inside your prose. End on a complete sentence.`;
        const castList = spec.characters.map((c) => `${c.name} (${c.role})`).join(', ');
        const prevSummary = summaries.slice(-2).join(' | ') || 'Opening chapter.';
        const prompt = `Book: "${spec.title}"
Genre: ${spec.genre} | Niche: ${spec.niche}
Narrator: ${spec.narrator}
Characters: ${castList || 'Invent natural grounded names'}
Recent context: ${prevSummary}

Write Chapter ${i + 1}: "${plan.title}"
Story beat: ${plan.beat}
Target length: ~${targetPerChapter} words. Output prose paragraphs only.`;

        const draftReply = await callLLMWithFallback(sys, prompt, {
          maxTokens: Math.min(2200, Math.round(targetPerChapter * 1.9) + 250),
          temperature: 0.78,
          preferred,
        });
        bb.llmCall({
          stage: 'draft',
          chapter: i + 1,
          backend: draftReply.backend,
          model: draftReply.model,
          ok: true,
          seconds: draftReply.seconds,
        });

        let body = trimToLastSentence(draftReply.text);
        let wc = wordCount(body);
        const cleanDraft = endsCleanly(body);
        bb.metric({
          chapter: i + 1,
          stage: 'draft',
          backend: draftReply.backend,
          model: draftReply.model,
          seconds: draftReply.seconds,
          prompt_tokens: draftReply.prompt_tokens,
          completion_tokens: draftReply.completion_tokens,
          finish_reason: draftReply.finish_reason,
          target_words: targetPerChapter,
          words_before: 0,
          words_after: wc,
          net_change: wc,
          accepted: true,
          truncated: !cleanDraft,
          ends_cleanly: cleanDraft,
          note: 'initial draft',
        });

        let note = 'draft';
        // Optional polish pass with 95% length gate from v1.6
        if (resolved.polish && body.length > 200) {
          job.stage = `Polishing chapter ${i + 1}/${chapterPlan.length}`;
          try {
            const polishReply = await callLLMWithFallback(
              'You are a careful line editor. Tighten pacing and sensory clarity without shortening the passage or adding clichés. Output the revised prose only.',
              `Polish this chapter passage. Keep all character names and plot beats intact and preserve at least 95% of its length:\n\n${body}`,
              {
                maxTokens: Math.min(2400, Math.round(wc * 1.9) + 250),
                temperature: 0.45,
                preferred,
              }
            );
            const candidate = trimToLastSentence(polishReply.text);
            const cwc = wordCount(candidate);
            const accepted = cwc >= wc * 0.95 && endsCleanly(candidate);
            bb.revision(
              i + 1,
              'polish',
              body,
              candidate,
              accepted,
              accepted ? 'kept polish' : 'rejected (<95% length or incomplete)'
            );
            bb.metric({
              chapter: i + 1,
              stage: 'polish',
              backend: polishReply.backend,
              model: polishReply.model,
              seconds: polishReply.seconds,
              prompt_tokens: polishReply.prompt_tokens,
              completion_tokens: polishReply.completion_tokens,
              finish_reason: polishReply.finish_reason,
              target_words: wc,
              words_before: wc,
              words_after: cwc,
              net_change: cwc - wc,
              accepted,
              truncated: !endsCleanly(candidate),
              ends_cleanly: endsCleanly(candidate),
              note: accepted ? 'polish accepted' : 'polish rejected (kept draft)',
            });
            if (accepted) {
              body = candidate;
              wc = cwc;
              note = 'draft + polish';
            } else {
              note = 'draft (polish rejected)';
            }
          } catch (err) {
            bb.error(`polish_ch_${i + 1}`, err);
          }
        }

        const sum = summarizeChapter(body);
        const cleanFinal = endsCleanly(body);
        chapters.push({
          number: i + 1,
          title: plan.title,
          body,
          summary: sum,
          word_count: wc,
          ends_cleanly: cleanFinal,
        });
        summaries.push(sum);
        chapterRows.push({
          chapter: i + 1,
          words: wc,
          target: targetPerChapter,
          ends_cleanly: cleanFinal,
          note,
        });
        job.chapters_done = i + 1;
        job.progress = 20 + Math.round((68 * (i + 1)) / chapterPlan.length);
        log(`Saved chapter ${i + 1}/${chapterPlan.length} (${wc} words · ${note})`);
      }
    }

    spec.chapter_summaries = summaries;
    const manuscript = assembleManuscript(spec, chapters);
    spec.word_count = wordCount(manuscript);

    const floor = Math.floor(spec.target_words * 0.85);
    const problems: string[] = [];
    if (spec.word_count < floor) {
      problems.push(
        `Total word count ${spec.word_count.toLocaleString()} is below floor ${floor.toLocaleString()}.`
      );
    }
    const broken = chapters.filter((c) => !c.ends_cleanly);
    if (broken.length > 0) {
      problems.push(`Chapters ending mid-sentence: ${broken.map((c) => c.number).join(', ')}`);
    }

    spec.generation_status = problems.length === 0 ? 'complete' : 'completed_with_deficiencies';
    spec.generation_problems = problems;

    job.stage = 'Running quality control & Black Box report';
    job.progress = 92;
    const qc = runQC(manuscript, spec, {
      minWords: floor,
      maxWords: Math.floor(spec.target_words * 1.35),
    });
    const qualityMd = formatQCReportMarkdown(spec.title, qc);
    const diagnostics = bb.finalize(
      spec.generation_status,
      spec.target_words,
      chapterRows,
      problems,
      qualityMd
    );

    const scopeId = SCOPE_IDS[Math.max(0, Math.min(2, req.settings.illustration_scope))] || 'cover_only';
    const styleId = STYLE_IDS[Math.max(0, Math.min(2, req.settings.illustration_style))] || 'atmospheric';
    const illustrations = generateIllustrations(
      spec,
      summaries,
      scopeId,
      styleId,
      req.settings.image_backend
    );

    const publishPack = buildPublishPack(spec, summaries, Boolean(illustrations.coverSvg));

    const book: GeneratedBook = {
      spec,
      chapters,
      manuscript,
      qc,
      research,
      diagnostics,
      publish_pack: publishPack,
      illustrations,
    };

    onBookReady(book);
    job.book = book;
    job.progress = 100;
    job.elapsed_seconds = Math.round((Date.now() - job.started_at) / 1000);
    job.status =
      spec.generation_status === 'complete' ? 'completed' : 'completed_with_deficiencies';
    job.stage =
      spec.generation_status === 'complete' ? 'Book complete' : 'Finished with deficiencies';
    log(`Done: "${spec.title}" — ${spec.word_count.toLocaleString()} words · QC ${qc.passed ? 'PASS' : 'ISSUES'}`);
  } catch (err) {
    job.status = 'failed';
    job.error = err instanceof Error ? err.message : String(err);
    job.stage = 'Stopped with an error';
    job.elapsed_seconds = Math.round((Date.now() - job.started_at) / 1000);
    log(`ERROR: ${job.error}`);
  }
}
