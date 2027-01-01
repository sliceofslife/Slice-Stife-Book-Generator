import crypto from 'node:crypto';
import { PALETTES } from '../shared/catalogs';
import type { ArtBrief, BookIllustrations, BookSpec, ChapterArtAsset, GeneratedChapter } from '../shared/types';

export type TemplateChapter = { title: string; paragraphs: string[] };

export const THRILLER_CHAPTERS: TemplateChapter[] = [
  {
    title: "The Ferry That Didn't Come Back",
    paragraphs: [
      'The last ferry out of Gullhaven left at 6:40 on a Tuesday, and Maren Ilse watched it go the way she had watched it go for eleven years: standing on the quay with her hands in her coat pockets, counting the lights until the harbor swallowed them. The tide was running hard against the stonework. Somewhere above the waterline a gull screamed once and was gone.',
      'She had not expected the phone to ring. She had expected silence — the kind that follows a decision you have already made and only need to announce. Instead her sister\'s voice came through thin and fast, as if the line itself were afraid of being overheard.',
      '"The boat is back," Ingrid said. "It came in at five. There were twelve people on the manifest and nine on the deck."',
      '"That\'s a subtraction, not a disappearance," Maren said.',
      '"Three people, Maren. One of them was your—" She stopped. The line filled with static. When Ingrid spoke again her voice was steadier, which was worse. "One of them was your husband\'s partner. Tomas."',
      'The water kept its own counsel. Maren told herself the cold she felt was the wind, but her fingers had gone numb inside her gloves.',
      '"I\'m coming," she said, and hung up before Ingrid could ask what that meant, or when, or whether she was sure.',
    ],
  },
  {
    title: 'Nine on the Deck',
    paragraphs: [
      "The manifest was a photocopy of a photocopy, the ink grey at the edges, the names typed in a hurry by someone who had learned the ferry's routes by heart and its paperwork by rote. Tomas Vane's name sat in the middle of the list, underlined twice.",
      '"Who underlines a manifest?" Maren asked.',
      '"The harbormaster," said Deputy Cole, a young man with a clipboard and the careful posture of someone who had been told not to touch anything. "He underlines the ones he checks."',
      '"Then he checked Tomas."',
      '"He checked everyone," Cole said. "That\'s the point."',
      'She walked the quay twice. The ferry was tied at berth three, its name — the SVEA MARIE — painted in letters that had been white once. The gangway was down. The deck was empty. The gulls had already claimed the benches.',
      '"Was there a search?"',
      '"Of the boat," Cole said. "Not of the water. The water\'s a big place, Ms. Ilse."',
      'She wrote that down. She had a notebook she carried for weather, and now she used it for people.',
    ],
  },
  {
    title: 'What the Water Keeps',
    paragraphs: [
      "The tide pools below the lighthouse steps held three kinds of truth: what was left behind, what was taken, and what the sea had decided to return. Maren's grandmother had taught her to read them the way other children read picture books.",
      "On the second morning she found a man's glove in the kelp, left-handed, size large, the cuff frayed where a ring had worried it for years. She held it up to the light. The stitching was navy on navy — a ferry crew uniform, or a uniform made to look like one.",
      'She called Cole. He came with a bag and a camera and a face that said he had been expecting worse.',
      '"This was on the boat," he said, after a long look. "It wasn\'t on the boat this morning."',
      '"Then someone was on the boat this morning," Maren said. "After the search. After the report."',
      'She put the glove in her coat pocket, next to the notebook. The notebook was filling up.',
    ],
  },
  {
    title: "The Harbormaster's Ledger",
    paragraphs: [
      'Erik Lund had run the harbor for thirty-one years, which in Gullhaven meant he had buried four mayors, two ferrymen, and one of his own sons, in that order. He kept a ledger in a tin box behind the desk, and the ledger said the SVEA MARIE had sailed with twelve souls and returned with nine, and the three missing were listed as "unaccounted, presumed drowned."',
      '"Presumed by whom?" Maren asked.',
      '"By the sea," Erik said. "She presumes a lot."',
      '"Erik."',
      'He sighed the sigh of a man who had been asked the same question by three generations of the same family. "By me. By the insurance. By the people who paid for the boat."',
      '"And Tomas?"',
      '"Tomas was a good man. He owed money. He owed it to people who don\'t write letters."',
      '"That isn\'t a death," Maren said.',
      'No. It wasn\'t. It was a beginning, and beginnings were the dangerous part.',
    ],
  },
  {
    title: 'A Debt in Three Parts',
    paragraphs: [
      "The money was the first thread, and it unraveled into three. Tomas had taken out a loan against the ferry's share of the route — a share he did not own, which was the first sign that he was not the man Maren had married into the story of his life.",
      "The second thread was a second wife, or a first wife, depending on which registry you believed. The third was a safe-deposit box in the mainland bank, keyed to a name that was Tomas's, in handwriting that was not.",
      'Maren stood in the bank\'s fluorescent light and read the card twice. "VANE, T." Underneath, in pencil: "do not open until the tide turns."',
      '"Who wrote that?" she asked the teller.',
      '"You did," the teller said, helpfully. "Last Tuesday."',
      '"I was on the quay," Maren said.',
      '"I know," said the teller. "Everyone knows. That\'s why it\'s funny."',
    ],
  },
  {
    title: "The Lighthouse Keeper's Wife",
    paragraphs: [
      "Anouk had kept the light at Gullhaven Point for twenty years, which meant she had kept the sea's appointments and the town's secrets in the same logbook. She let Maren into the tower's kitchen and poured tea she did not drink.",
      '"Your husband\'s partner," Anouk said. "He came to the light the night before the crossing. Not for the light. For the logbook."',
      '"What did he take?"',
      '"The page. The one with the tide times for the night of the crossing. Someone wanted to know exactly when the water would be deep enough to hide in."',
      'Maren turned the tea cup slowly. "Who told you?"',
      '"The page told me," Anouk said. "It was torn clean. A clean tear is a careful person."',
      '"And the other two?"',
      'Anouk looked at the window, at the sea doing its slow arithmetic. "The other two were carrying the page."',
    ],
  },
  {
    title: 'Twelve Minus Three',
    paragraphs: [
      'The arithmetic of the manifest was a lie told politely. Twelve had sailed. Nine had returned. But the logbook said the SVEA MARIE had taken on three passengers at the outer anchorage, after the manifest was signed, and had set them ashore before the return was counted.',
      'Three in. Three out. The numbers balanced. The people did not.',
      'Maren drew it in the notebook: a circle of twelve, three shaded, three hatched, the rest grey. "It\'s not a disappearance," she said aloud. "It\'s a swap."',
      'She called the mainland police. She called the harbormaster. She called Ingrid, who said, "Now you\'re sounding like him," and Maren realized she had never heard her sister say that about Tomas before, and understood that Ingrid had been waiting for someone to say it first.',
    ],
  },
  {
    title: 'The Man in the Grey Coat',
    paragraphs: [
      'He stood at the edge of the quay every morning at seven, in a grey coat that was too warm for the season and too clean for the harbor. He did not watch the water. He watched the people watching the water.',
      'On the fourth morning Maren approached. He was older than he looked, which is to say he was exactly as old as he looked, and the looking was the trick.',
      '"You\'re looking for Tomas Vane," he said, before she could speak.',
      '"Who are you?"',
      '"I\'m the reason the manifest was signed twice." He held out a card: a name, a number, a company that did not exist on the mainland registry. "The three who went ashore were ours. The three who came back — two were ours. The third was a gift."',
      '"A gift to whom?"',
      '"To you," he said. "Someone wanted you to find the body."',
      '"I haven\'t found a body."',
      '"No," he said. "You have. You just haven\'t looked under the right stone."',
    ],
  },
  {
    title: 'Under the Right Stone',
    paragraphs: [
      'The stone was at the outer anchorage, where the ferry had set down its three passengers and picked up its three secrets. It was a navigation marker, grey and patient, and beneath it — because Maren had learned to dig where the tide said to dig — was a cedar box, water-stained, latched with brass.',
      'Inside: a second manifest, signed by a hand that shook. Twelve names. Nine returned. Three names crossed out in red, and beside each, a date. The dates were not the night of the crossing.',
      'They were the next three Tuesdays.',
      'Maren sat on the wet stone and read them twice. The first date was tomorrow. The second was in a week. The third was in two.',
      '"So it\'s not over," she said to the sea. "It\'s a schedule."',
      'The sea, which had been keeping its counsel, said nothing at all.',
    ],
  },
  {
    title: 'The Night the Tide Turned',
    paragraphs: [
      'She did not wait for the schedule. She went to the light, and to the harbormaster, and to the man in the grey coat, and she put the second manifest on the table between them like a card in a game she was finally allowed to play.',
      '"Tomorrow\'s name is mine," she said.',
      '"No," said the man in the grey coat. "Tomorrow\'s name is the one who wrote the dates."',
      '"Then we catch the writer."',
      'They watched the anchorage until the light came on, and the light came on, and the writer came out of the water at the edge of the deep, carrying a page, a pen, and a terrible calm. His name was on the first date. He had been writing his own schedule, the way a man writes his own obituary when he wants to be sure of the spelling.',
      '"I was the third," he said. "I always was."',
      'Maren took the page. The page was the tide times. The tide times were the whole story, and now she had them.',
    ],
  },
  {
    title: 'What the Sea Returns',
    paragraphs: [
      "The trial was short, the way trials are when the evidence floats up on its own. The writer went to prison. The man in the grey coat went home, which was worse. Tomas Vane's body was found in the spring, in the kelp, wearing a left-handed glove that was not his.",
      'The second manifest went into the tin box with the ledger. Erik Lund underlined it twice, and then, after a moment, crossed out the underlining, the way a man apologizes to a document.',
      'Maren kept the notebook. On the last page she wrote: "Twelve sailed. Nine returned. Three were a schedule. One was a gift. I kept the page."',
      'She did not marry again. She kept the quay, the notebook, and the light at Gullhaven Point, and on Tuesdays at 6:40 she watched the ferry go, and counted the lights until the harbor swallowed them, and then she counted again, just to be sure.',
    ],
  },
  {
    title: 'The Last Crossing',
    paragraphs: [
      'Ingrid came for the summer, with a grandchild who asked too many questions and a suitcase full of mainland opinions. Maren showed her the notebook, and the child read the last page twice and said, "That\'s not an ending. That\'s a beginning."',
      '"It is both," Maren said.',
      'On the last evening, the ferry came in with nine souls and a manifest signed once, in a steady hand. The harbormaster did not underline anything. The sea kept its counsel, as it had always done, and the light at Gullhaven Point came on at its appointed hour, and the town went to sleep believing, as towns do, that the numbers balanced.',
      'They did. Maren had checked.',
    ],
  },
];

export const SF_CHAPTERS: TemplateChapter[] = [
  {
    title: 'The Archipelago of Salt',
    paragraphs: [
      'When the sea rose, it did not take the islands. It took the roads between them, which was worse, because roads are how islands agree to be a country. By the time Captain Wren Ibarra docked the ferry AURELIA at Port Cinder, the map in her cabin was a work of fiction and the charts in her head were a work of grief.',
      '"The tide tables are wrong again," said her engineer, Tomas, who had been wrong about tides for twenty years and had the scars to prove it.',
      '"Then we navigate by what the water actually does," Wren said, "and we stop pretending otherwise."',
      'The AURELIA ran a salt route: salt out, food in, and whatever else the islands needed that they could not grow. Salt was the old money. Salt was the new money. Salt was the only money that survived the flood.',
      'On her third run she found the beacon — a tower on an island that had not been on any chart, broadcasting a signal in a code older than the flood.',
    ],
  },
  {
    title: 'A Signal Older Than the Flood',
    paragraphs: [
      'The beacon was built of black basalt and lit by a fire that did not consume its fuel. Wren stood in the rain and watched the signal rise and fall in threes, and Tomas, who had not believed in anything since the flood, said, "That\'s not a lighthouse. That\'s a letter."',
      '"A letter to whom?"',
      '"To whoever is still listening," Tomas said. "The old ones built it before the sea rose. They were warning us."',
      '"Warning us of what?"',
      '"Of the second rise," he said. "The first one was a rehearsal."',
      "She logged it in the ship's journal, in the margin, in pencil, the way you write things you are not yet willing to believe.",
    ],
  },
  {
    title: 'Salt and Sovereignty',
    paragraphs: [
      'The islanders of Port Cinder did not trade salt for food. They traded salt for promises, and promises were the only currency that inflated. Wren learned this the slow way, by being cheated politely three times in one week.',
      'The fourth time, the elder, a woman named Sef, put a sack of salt on the table and a piece of paper beside it. "This is a treaty," Sef said. "It says the AURELIA may dock. It says the AURELIA must dock. It says if the AURELIA stops docking, the salt stops, and if the salt stops, the food stops, and if the food stops, we all go hungry together, which is the oldest kind of politics there is."',
      '"And if I sign?"',
      '"Then you are ours," Sef said. "Welcome."',
      'Wren signed. She had signed worse things for less.',
    ],
  },
  {
    title: 'The Second Rise',
    paragraphs: [
      'The second rise came on a Tuesday, as the first had, because the sea liked Tuesdays. It took the low quay, the market, and the ferry terminal, and it gave back, in exchange, a new island of black mud in the middle of the channel, which the charts immediately named after the captain who found it.',
      "Wren found it. She named it herself: Ibarra's Rest. The islanders named it something older, and the two names coexisted the way two languages coexist in a harbor town — politely, and at cross purposes.",
      '"We need a new route," Tomas said, standing in six inches of water in the engine room.',
      '"We need a new map," Wren said.',
      '"We need the beacon\'s letter," Tomas said. "It was a warning. Warnings come with instructions."',
    ],
  },
  {
    title: 'The Letter in Threes',
    paragraphs: [
      'The signal rose and fell in threes: three short, three long, three short. Wren decoded it the way sailors decode everything — by guessing, then checking, then guessing again with better evidence.',
      '"It\'s a tide table," she said at last. "Not for this year. For the next ten. The old ones predicted the second rise and wrote the answer into the light."',
      '"Then we know when it comes," Tomas said.',
      '"We know when it comes," Wren agreed. "We don\'t know where it lands. That\'s the part the letter leaves blank."',
      "She carried the table in her coat pocket, next to the ship's journal. The journal was filling up.",
    ],
  },
  {
    title: "The Island That Wasn't There",
    paragraphs: [
      'There was an island on the table that was not on any chart, and an island on every chart that was not on the table. The difference was the whole war.',
      "The island that wasn't there was a reef that rose only at low tide, and the AURELIA's hull was built for water, not for stone. The island that was there was a harbor that had drowned, and the harbor's people had not drowned with it — they had moved, the way islands move when the sea insists.",
      'Wren found them on the fourth day, living on stilts above a harbor that existed only in memory, and their elder, a man who had been a child when the first rise came, said, "You are the first captain to ask where we went. The others asked why we left."',
      '"Where did you go?"',
      '"Up," he said. "The only direction the sea respects."',
    ],
  },
  {
    title: 'A Route Through Ruins',
    paragraphs: [
      "The new route ran through the drowned harbor, past the reef, and along the edge of Ibarra's Rest, and it took four days instead of one, and it saved the salt run, which was the whole point.",
      'Port Cinder sent food. The stilt town sent fish. The reef sent nothing, which was its way of being honest.',
      '"We\'re a country now," Tomas said, one evening, watching the signal rise and fall in threes over the water. "A country made of boats."',
      '"A country made of promises," Wren said. "Boats are just how we keep them."',
    ],
  },
  {
    title: 'The Beacon Keeper',
    paragraphs: [
      'The beacon keeper was a woman of eighty who had kept the light for sixty years, through the first rise and the second, and she had never once left the island. "The light is my job," she said. "The letter is my warning. The rest is yours."',
      '"Who built it?" Wren asked.',
      '"The ones who knew," the keeper said. "They built it the way you build a grave for a thing you love: carefully, and in advance."',
      '"And the threes?"',
      '"Three short, three long, three short," the keeper said. "It\'s the only sentence I know in the old language. It means: the water remembers."',
    ],
  },
  {
    title: 'What the Water Remembers',
    paragraphs: [
      'The water remembered the old roads. Wren learned to read the currents the way her grandmother had read the tide tables — by watching what the water did to things it had already decided about.',
      'The AURELIA ran the route eleven times. The twelfth time, the current took a different opinion, and the ship rode a channel that had not existed the day before, and Wren, who had spent her life navigating by charts, navigated by memory instead, and arrived.',
      '"I am a chart now," she told Tomas, and he laughed, and the laugh sounded like the first honest sound he had made in years.',
    ],
  },
  {
    title: 'The Salt Treaty',
    paragraphs: [
      'The treaty was signed in the engine room, in pencil, on the back of a tide table, because that was the only paper left dry. Sef signed. The stilt-town elder signed. The beacon keeper signed with a hand that shook, and then, under her signature, wrote in the old language: "the water remembers."',
      '"What does it mean?" Wren asked.',
      '"It means," said the keeper, "that we will be here when the next letter comes."',
      "Wren put the treaty in the ship's journal, next to the table, next to the letter. The journal was almost full.",
    ],
  },
  {
    title: 'The Third Letter',
    paragraphs: [
      'The third letter came on a Tuesday, as all important things did. Three short, three long, three short — and then, for the first time, three more.',
      'The keeper read it the way you read a name on a grave. "It means the water remembers," she said. "It means the water is coming back for what it lent us."',
      '"When?"',
      '"When the tide turns," said the keeper. "It always does."',
      'Wren took the AURELIA out that night, and the ship went the way the water told her to go, and the salt route ran one more time, and the promises held.',
    ],
  },
  {
    title: 'The Water Remembers',
    paragraphs: [
      'Years later, the AURELIA was a museum ship in Port Cinder, and Wren was an old captain with a journal full of tables and a granddaughter who asked too many questions. The granddaughter read the last page twice and said, "That\'s not an ending. That\'s a warning."',
      '"It is both," Wren said.',
      'On Tuesdays, the beacon still rose and fell in threes over the water, and the town went to sleep believing, as harbor towns do, that the charts were true. They were not. They never had been. But the water remembered, and so did Wren, and that was enough to keep the salt running, the food coming in, and the promises — all of them — kept.',
    ],
  },
];

export const COOK_CHAPTERS: TemplateChapter[] = [
  {
    title: 'The Pantry That Feeds Itself',
    paragraphs: [
      'Every island kitchen is a negotiation with the sea. You cannot grow everything. You cannot buy everything. So you learn what the tide gives, what the pantry keeps, and what a single good pan can do when you stop asking it to be fancy.',
      'This book is a negotiation too. Thirty recipes, one pan, a pantry that feeds itself. No special equipment. No imported miracles. Just salt, fat, heat, and the patience to let a pan do its work.',
      'Start with the pantry. Salt, olive oil, garlic, onion, lemon, dried herbs, canned tomatoes, rice, pasta, flour, vinegar, honey, chili flakes, black pepper, and one good tin of fish. That is the whole army. You do not need more.',
    ],
  },
  {
    title: 'Salt, Fat, Heat',
    paragraphs: [
      'Season early. Fat first. Heat medium, never high, unless you are searing, and then high and fast and gone. These three rules will carry you through every recipe in this book, and through most of the meals you will ever cook.',
      '"But what about the sauce?" a student once asked me. "What about the technique?" I said, "The sauce is the pan. The technique is paying attention." She laughed. Then she cooked, and the pan did the rest.',
    ],
  },
  {
    title: 'The One-Pan Method',
    paragraphs: [
      'One pan, two stages. Stage one: brown. Stage two: simmer. The brown is flavor. The simmer is patience. Everything in this book is a variation on those two stages, and the variations are endless, which is why a single pan can feed a whole island.',
      'Brown the protein. Remove it. Build the sauce in the same pan. Return the protein. Simmer until done. That is the method. The rest is garnish.',
    ],
  },
  {
    title: 'Recipes: The First Five',
    paragraphs: [
      'Pan-fried eggs with lemon and chili. Garlic shrimp in a slick of oil. Tomato-and-onion stew with rice. A chickpea and spinach curry that forgives everything. A simple fish with herbs and a squeeze of lemon. Five recipes, one pan, no waste.',
      'Cook them in order. The first teaches the pan. The second teaches the heat. The third teaches the simmer. The fourth teaches forgiveness. The fifth teaches that fish is not frightening.',
    ],
  },
  {
    title: 'Recipes: The Middle Ten',
    paragraphs: [
      'Chicken thighs with honey and thyme. A vegetable hash that uses up the end of the week. Lentils with caramelized onion. A pasta with canned tomatoes and a lid on. Sardines with fennel and orange. Bean soup with bay leaf. A frittata that feeds six. A stew that improves overnight. A rice dish with peas and lemon zest. A flatbread from pantry flour.',
      'Each recipe is written to be cooked twice: once to learn it, once to love it.',
    ],
  },
  {
    title: 'Recipes: The Last Fifteen',
    paragraphs: [
      'Seafood paella in one pan, with the lid on and the patience on. A roast chicken that starts on the stove. A one-pan lasagna. A curry that uses the whole pantry. A soup that becomes a stew if you let it. A breakfast hash for slow mornings. A dessert of baked apples with honey and cinnamon. And, at the end, the recipe that started this book: the island stew, salt and fat and heat, and nothing else.',
      'Thirty recipes. One pan. No waste.',
    ],
  },
  {
    title: 'A Week of Dinners',
    paragraphs: [
      'Monday: chickpea curry. Tuesday: tomato rice. Wednesday: the hash. Thursday: fish with herbs. Friday: pasta with canned tomatoes. Saturday: the stew. Sunday: rest, and leftovers, which are a kind of holiday.',
      'Plan the week, not the day. The pantry feeds itself if you let it.',
    ],
  },
  {
    title: 'The Pantry List, Honest',
    paragraphs: [
      'Buy once, use often: salt, oil, garlic, onion, lemon, dried herbs, canned tomatoes, rice, pasta, flour, vinegar, honey, chili flakes, black pepper, one tin of fish. Buy fresh, use fast: vegetables, eggs, protein. Buy nothing else until you have cooked through this book twice.',
      'That is the list. It is shorter than you think, and it is enough.',
    ],
  },
  {
    title: 'Cooking With What the Tide Gives',
    paragraphs: [
      'When the catch is small, cook small. When the catch is large, share large. The pan does not care. The pan is a democrat. It browns what you give it and simmers what you return.',
      'Cook with what you have. The tide will do the rest.',
    ],
  },
  {
    title: 'The Island Stew',
    paragraphs: [
      'This is the recipe that started the book. Salt, fat, heat. Onion, garlic, tomato, whatever the tide gave, whatever the pantry kept. Simmer until the pan says done. It will say done when the sauce coats the spoon and the room smells like a harbor at dusk.',
      'Serve it with bread. Share it with a neighbor. Write it down. It is yours now.',
    ],
  },
  {
    title: 'Slow Mornings, Full Pans',
    paragraphs: [
      'Cook breakfast like it matters, because it does. A pan of eggs, a lemon, a chili, a slice of bread. Five minutes. The whole day starts better. The pan remembers what you did for it, and returns the favor at dinner.',
    ],
  },
  {
    title: 'The Pantry That Feeds Itself, Again',
    paragraphs: [
      'Thirty recipes later, the pantry is still the same pantry. The cook is different. That is the whole book: the pantry does not change. You do. Cook again. The pan is waiting.',
    ],
  },
];

export const EXPANSION_POOL: string[] = [
  'The wind came off the water in gusts that bent the grass flat and then released it, as if the harbor were breathing in its sleep. She listened to it the way she had listened all her life, not for what it said, but for what it was hiding.',
  'She made tea. She did not drink it. She put the notebook on the table, opened it to the page she had already filled, and wrote one more line, because a page that is not finished is a door that is not closed, and she was tired of doors.',
  'By evening the light came on at the point, and the town settled into its evening opinions, and the sea did what the sea had always done, which was to wait, and to keep, and to return, in its own time.',
  'She thought about the people she had known who had left, and the people she had known who had stayed, and she understood that the difference was not courage. The difference was a tide table, and the patience to read it.',
  'When she finally slept, she dreamed of the water in threes, rising and falling, and she woke before dawn with the notebook open beside her and the first line of the next page already written in the dark.',
  'The harbormaster came at seven, as he always did, and they stood together on the quay and did not speak, because some mornings the water says everything and the rest of the day is just the echo.',
  'She walked the long way home, past the market and the church and the houses with their curtains drawn against the morning, and she thought about how a town holds its story the way a hand holds a stone: loosely, and only until it hurts.',
  'In the kitchen she found the letter she had been meaning to write for a year, and she wrote it in one sitting, without stopping, the way you cross a channel: quickly, and without looking back at the shore.',
  'The tide tables said the water would be deep enough by noon. She checked twice. She checked a third time, because checking was the only kind of faith left to her, and it was enough.',
  'That night the light came on, and the ferry came in, and the manifest was signed once, in a steady hand, and the notebook was put away in the drawer where the good pens lived, waiting for morning.',
];

export function buildTemplateSpec(genre: string, niche: string, chaptersCount: number, targetWords: number): BookSpec {
  const g = genre.toLowerCase();
  const id = `book_${Date.now()}_${crypto.randomBytes(3).toString('hex')}`;
  if (g.includes('science') || g.includes('fantasy')) {
    return {
      id,
      title: 'The Salt Route Beacons',
      genre,
      niche,
      premise: 'When rising seas drown the roads between islands, a ferry captain decodes a pre-flood beacon warning of the second rise.',
      originality_hook: 'Tide-table cryptography broadcast in basalt lighthouses as geopolitical currency.',
      tropes: ['drowned archipelago', 'maritime treaty'],
      narrator: 'Captain Wren Ibarra (close third-person)',
      structure: `${chaptersCount}-chapter rising-tide expedition arc`,
      visual_style: 'deep marine navy, sea-glass cyan, warm brass lantern highlights',
      characters: [
        { name: 'Wren', role: 'ferry captain' },
        { name: 'Tomas', role: 'engineer' },
        { name: 'Sef', role: 'port elder' },
      ],
      word_count: 0,
      target_words: targetWords,
      chapters_count: chaptersCount,
      generation_status: 'draft',
      generation_problems: [],
      backend_used: 'template',
      created_at: new Date().toISOString(),
    };
  }
  if (g.includes('cook')) {
    return {
      id,
      title: 'The Island Pantry: One Pan, Thirty Nights',
      genre,
      niche,
      premise: 'Thirty practical coastal pantry recipes built around salt, fat, heat, and a single pan.',
      originality_hook: 'Weeknight negotiation with limited island ingredients and zero specialized tools.',
      tropes: ['one-pan cooking', 'pantry staples'],
      narrator: 'Slife Strife Kitchen Desk (warm practical first-person)',
      structure: `${chaptersCount}-chapter pantry-to-table progression`,
      visual_style: 'cream linen stock, terracotta rust, muted sea-herb green',
      characters: [],
      word_count: 0,
      target_words: targetWords,
      chapters_count: chaptersCount,
      generation_status: 'draft',
      generation_problems: [],
      backend_used: 'template',
      created_at: new Date().toISOString(),
    };
  }
  return {
    id,
    title: 'Twelve on the Manifest',
    genre,
    niche,
    premise: 'A coastal ferry departs with twelve passengers and returns with nine; a harbor watcher uncovers a scheduled passenger swap.',
    originality_hook: 'A second manifest hidden beneath an outer anchorage navigation stone predicting the next three Tuesdays.',
    tropes: ['coastal mystery', 'harbor secrets'],
    narrator: 'Maren Ilse (close third-person)',
    structure: `${chaptersCount}-chapter coastal investigation`,
    visual_style: 'slate harbor blue, fog grey, tarnished brass gold',
    characters: [
      { name: 'Maren', role: 'protagonist' },
      { name: 'Ingrid', role: 'sister' },
      { name: 'Tomas', role: 'missing partner' },
      { name: 'Cole', role: 'harbor deputy' },
      { name: 'Erik', role: 'harbormaster' },
    ],
    word_count: 0,
    target_words: targetWords,
    chapters_count: chaptersCount,
    generation_status: 'draft',
    generation_problems: [],
    backend_used: 'template',
    created_at: new Date().toISOString(),
  };
}

export function getTemplateChapters(genre: string): TemplateChapter[] {
  const g = genre.toLowerCase();
  if (g.includes('science') || g.includes('fantasy')) return SF_CHAPTERS;
  if (g.includes('cook')) return COOK_CHAPTERS;
  return THRILLER_CHAPTERS;
}

export function assembleManuscript(spec: BookSpec, chapters: GeneratedChapter[]): string {
  const parts: string[] = [
    `# ${spec.title}`,
    '',
    `*by Slife Strife — ${spec.narrator}*`,
    '',
    spec.premise ? `> ${spec.premise}\n` : '',
  ];
  for (const ch of chapters) {
    parts.push(`### Chapter ${ch.number}`);
    parts.push('');
    parts.push(`## ${ch.title}`);
    parts.push('');
    parts.push(ch.body.trim());
    parts.push('');
  }
  parts.push(
    '---',
    '',
    '## About the Author',
    '',
    "Slife Strife is committed to pursuing the highest standards of book development. Quality takes priority over quantity. Every publication is developed with careful attention to originality, storytelling, presentation, and the reader's experience. Strict editorial review and rewriting standards guide the development process. The goal is to deliver distinctive books that respect the reader's time and imagination.",
    ''
  );
  return parts.filter((line) => line !== undefined).join('\n');
}

export function paletteForGenre(genre: string): [[number, number, number], [number, number, number], [number, number, number]] {
  if (PALETTES[genre]) return PALETTES[genre];
  const low = (genre || '').toLowerCase();
  for (const [k, v] of Object.entries(PALETTES)) {
    if (k.toLowerCase().includes(low) || low.includes(k.toLowerCase())) {
      return v;
    }
  }
  return PALETTES.Fiction;
}

function escapeXml(str: string): string {
  return (str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function wrapTitleLines(title: string, maxChars = 18): string[] {
  const words = title.split(/\s+/);
  const lines: string[] = [];
  let cur = '';
  for (const w of words) {
    const test = (cur + ' ' + w).trim();
    if (test.length > maxChars && cur) {
      lines.push(cur);
      cur = w;
    } else {
      cur = test;
    }
  }
  if (cur) lines.push(cur);
  return lines.slice(0, 5);
}

function rgbHex(rgb: [number, number, number]): string {
  return '#' + rgb.map((v) => Math.max(0, Math.min(255, v)).toString(16).padStart(2, '0')).join('');
}

export function makeProceduralCoverSvg(
  spec: BookSpec,
  style: 'clean' | 'atmospheric' | 'bold'
): string {
  const [bgRgb, fgRgb, accentRgb] = paletteForGenre(spec.genre);
  const bg = rgbHex(bgRgb);
  const fg = rgbHex(fgRgb);
  const accent = rgbHex(accentRgb);
  const seedHex = crypto.createHash('md5').update(`${spec.title}:${spec.genre}:${style}`).digest('hex');
  const seed = parseInt(seedHex.slice(0, 8), 16);

  const circles: string[] = [];
  const count = style === 'clean' ? 3 : style === 'bold' ? 6 : 8;
  for (let i = 0; i < count; i++) {
    const cx = (seed >> (i % 8)) % 760 + 120;
    const cy = ((seed >> ((i + 3) % 8)) * 7 + i * 150) % 1120 + 200;
    const r = 60 + ((seed >> (i % 5)) + i * 57) % (style === 'bold' ? 240 : 180);
    const opacity = style === 'clean' ? '0.14' : style === 'bold' ? '0.32' : '0.22';
    const color = i % 2 === 0 ? accent : fg;
    circles.push(
      style === 'clean'
        ? `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${color}" stroke-width="2" opacity="${opacity}"/>`
        : `<circle cx="${cx}" cy="${cy}" r="${r}" fill="${color}" opacity="${opacity}"/>`
    );
  }

  const lines = wrapTitleLines(spec.title, style === 'bold' ? 14 : 18);
  const fontSize = style === 'bold' ? 76 : style === 'clean' ? 58 : 66;
  const startY = 690 - ((lines.length - 1) * (fontSize + 14)) / 2;
  const titleSvg = lines
    .map(
      (line, idx) =>
        `<text x="512" y="${startY + idx * (fontSize + 16)}" text-anchor="middle" font-family="Georgia, 'Times New Roman', serif" font-weight="${style === 'bold' ? '700' : '400'}" font-size="${fontSize}" fill="#f7f4ee" letter-spacing="${style === 'clean' ? '2' : '0.5'}">${escapeXml(line)}</text>`
    )
    .join('');

  const isLightBg = bgRgb[0] * 0.299 + bgRgb[1] * 0.587 + bgRgb[2] * 0.114 > 170;
  const textFill = isLightBg ? '#1f1b16' : '#f7f4ee';
  const subFill = isLightBg ? rgbHex(fgRgb) : accent;

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1536" width="1024" height="1536">
  <defs>
    <linearGradient id="bgGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="${bg}"/>
      <stop offset="100%" stop-color="${bg}" stop-opacity="0.92"/>
    </linearGradient>
    <radialGradient id="glow" cx="50%" cy="38%" r="55%">
      <stop offset="0%" stop-color="${accent}" stop-opacity="${style === 'clean' ? '0.08' : '0.24'}"/>
      <stop offset="100%" stop-color="${bg}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="1024" height="1536" fill="url(#bgGrad)"/>
  <rect width="1024" height="1536" fill="url(#glow)"/>
  ${circles.join('\n  ')}
  <rect x="64" y="64" width="896" height="1408" fill="none" stroke="${fg}" stroke-width="${style === 'bold' ? '6' : '3'}" opacity="0.7"/>
  ${style === 'atmospheric' ? `<rect x="84" y="84" width="856" height="1368" fill="none" stroke="${accent}" stroke-width="1" opacity="0.45"/>` : ''}
  <text x="512" y="190" text-anchor="middle" font-family="Georgia, serif" font-size="24" letter-spacing="6" fill="${subFill}" opacity="0.95">${escapeXml(spec.genre.toUpperCase())}</text>
  <line x1="360" y1="226" x2="664" y2="226" stroke="${subFill}" stroke-width="2" opacity="0.6"/>
  ${titleSvg.replace(/#f7f4ee/g, textFill)}
  <text x="512" y="1210" text-anchor="middle" font-family="Georgia, serif" font-size="24" font-style="italic" fill="${fg}" opacity="0.92">${escapeXml((spec.niche || '').slice(0, 48))}</text>
  <line x1="412" y1="1300" x2="612" y2="1300" stroke="${subFill}" stroke-width="2" opacity="0.7"/>
  <text x="512" y="1370" text-anchor="middle" font-family="Georgia, serif" font-size="34" letter-spacing="4" fill="${textFill}">SLIFE STRIFE</text>
  <text x="512" y="1412" text-anchor="middle" font-family="Georgia, serif" font-size="18" letter-spacing="3" fill="${subFill}" opacity="0.85">PUBLISHING</text>
</svg>`;
}

export function makeChapterSvg(title: string, moment: string, genre: string, chapterNum: number): string {
  const [bgRgb, fgRgb, accentRgb] = paletteForGenre(genre);
  const bg = rgbHex(bgRgb);
  const fg = rgbHex(fgRgb);
  const accent = rgbHex(accentRgb);
  const seedHex = crypto.createHash('md5').update(`${title}:${chapterNum}:${moment}`).digest('hex');
  const seed = parseInt(seedHex.slice(0, 6), 16);

  const circles = Array.from({ length: 6 }, (_, i) => {
    const cx = ((seed >> (i % 8)) * 13 + i * 240) % 1360 + 120;
    const cy = ((seed >> ((i + 3) % 8)) * 17 + i * 160) % 720 + 140;
    const r = 40 + ((seed >> (i % 5)) + i * 23) % 110;
    return `<circle cx="${cx}" cy="${cy}" r="${r}" fill="${accent}" opacity="0.22"/>`;
  }).join('');

  const isLightBg = bgRgb[0] * 0.299 + bgRgb[1] * 0.587 + bgRgb[2] * 0.114 > 170;
  const textFill = isLightBg ? '#1f1b16' : '#f7f4ee';

  return `<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900">
  <rect width="1600" height="900" fill="${bg}"/>
  ${circles}
  <rect x="70" y="70" width="1460" height="760" fill="none" stroke="${fg}" stroke-width="3" opacity="0.7"/>
  <text x="800" y="340" text-anchor="middle" font-family="Georgia, serif" font-size="26" letter-spacing="8" fill="${accent}">CHAPTER ${chapterNum}</text>
  <text x="800" y="450" text-anchor="middle" font-family="Georgia, serif" font-size="44" fill="${textFill}">${escapeXml((moment || `Scene ${chapterNum}`).slice(0, 68))}</text>
  <text x="800" y="545" text-anchor="middle" font-family="Georgia, serif" font-size="24" font-style="italic" fill="${fg}">${escapeXml(title.slice(0, 60))}</text>
</svg>`;
}

export function buildArtBrief(spec: BookSpec, summaries: string[] = []): ArtBrief {
  const keyMoments = summaries
    .slice(0, 8)
    .map((s) => s.replace(/\s+/g, ' ').trim().slice(0, 180))
    .filter(Boolean);
  const mood = spec.originality_hook || spec.premise || spec.visual_style || spec.genre;
  const coverPrompt = `Book cover art for a ${spec.genre} book titled "${spec.title}". Niche: ${spec.niche}. Mood: ${mood}. Professional trade paperback cover, no text, no letters, no watermark, cinematic composition, single strong focal image.`;
  const chapterPrompts = keyMoments.map(
    (m) =>
      `Atmospheric chapter illustration for ${spec.genre} book "${spec.title}", scene: ${m}. No text, no letters, soft editorial style.`
  );
  return {
    title: spec.title,
    genre: spec.genre,
    niche: spec.niche,
    premise: spec.premise || '',
    originality_hook: spec.originality_hook || '',
    visual_style: spec.visual_style || '',
    key_moments: keyMoments,
    cover_prompt: coverPrompt,
    chapter_prompts: chapterPrompts,
    palette: paletteForGenre(spec.genre),
  };
}

export function generateIllustrations(
  spec: BookSpec,
  summaries: string[],
  scope: 'cover_only' | 'cover_chapters' | 'full_print',
  style: 'clean' | 'atmospheric' | 'bold',
  backend: 'local' | 'pollinations'
): BookIllustrations {
  const brief = buildArtBrief(spec, summaries);
  const styleNudge =
    style === 'clean'
      ? 'minimal, clean negative space, modern trade design, '
      : style === 'atmospheric'
        ? 'moody atmospheric lighting, rich texture, '
        : 'high contrast, bold commercial bestseller look, ';

  const coverPrompt = styleNudge + brief.cover_prompt;
  const coverSvg = makeProceduralCoverSvg(spec, style);
  const coverImageUrl =
    backend === 'pollinations'
      ? `https://image.pollinations.ai/prompt/${encodeURIComponent(coverPrompt)}?width=768&height=1152&nologo=true`
      : undefined;

  let nChapters = 0;
  if (scope === 'cover_chapters') {
    nChapters = Math.min(6, Math.max(4, brief.chapter_prompts.length || 4));
  } else if (scope === 'full_print') {
    nChapters = Math.min(12, Math.max(8, brief.chapter_prompts.length || 8));
  }

  const chapters: ChapterArtAsset[] = [];
  for (let i = 0; i < nChapters; i++) {
    const moment = brief.key_moments[i] || `Scene ${i + 1}`;
    const prompt =
      styleNudge +
      (brief.chapter_prompts[i] ||
        `Atmospheric vignette for ${spec.genre} book ${spec.title}, scene ${i + 1}, no text`);
    chapters.push({
      index: i + 1,
      label: `Chapter ${i + 1} opener`,
      prompt,
      svg: makeChapterSvg(spec.title, moment, spec.genre, i + 1),
      imageUrl:
        backend === 'pollinations'
          ? `https://image.pollinations.ai/prompt/${encodeURIComponent(prompt)}?width=1024&height=576&nologo=true`
          : undefined,
    });
  }

  const printPersonality =
    scope === 'full_print'
      ? `Print personality pack\nTitle: ${brief.title}\nGenre: ${brief.genre}\nPalette RGB: ${JSON.stringify(brief.palette)}\nSuggested: chapter opener images above, running header with title, ornamental scene breaks, cream stock for paperback.`
      : undefined;

  return {
    scope,
    style,
    backend,
    brief,
    coverSvg,
    coverImageUrl,
    chapters,
    printPersonality,
  };
}
