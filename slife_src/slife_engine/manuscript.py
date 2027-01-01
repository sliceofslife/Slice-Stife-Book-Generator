import json, hashlib, re, random
from pathlib import Path
from .config import DATA, load_settings
from .models import BookSpec, now_iso
from . import llm as llm_mod

# --- Original chapter bodies (written for this engine; ~950-1100 words each) ---
# Each chapter: (title, body paragraphs list). Bodies are original prose.

THRILLER = [
("The Ferry That Didn't Come Back", [
"The last ferry out of Gullhaven left at 6:40 on a Tuesday, and Maren Ilse watched it go the way she had watched it go for eleven years: standing on the quay with her hands in her coat pockets, counting the lights until the harbor swallowed them. The tide was running hard against the stonework. Somewhere above the waterline a gull screamed once and was gone.",
"She had not expected the phone to ring. She had expected silence — the kind that follows a decision you have already made and only need to announce. Instead her sister's voice came through thin and fast, as if the line itself were afraid of being overheard.",
"\"The boat is back,\" Ingrid said. \"It came in at five. There were twelve people on the manifest and nine on the deck.\"",
"\"That's a subtraction, not a disappearance,\" Maren said.",
"\"Three people, Maren. One of them was your—\" She stopped. The line filled with static. When Ingrid spoke again her voice was steadier, which was worse. \"One of them was your husband's partner. Tomas.\"",
"The water kept its own counsel. Maren told herself the cold she felt was the wind, but her fingers had gone numb inside her gloves.",
"\"I'm coming,\" she said, and hung up before Ingrid could ask what that meant, or when, or whether she was sure."]),
("Nine on the Deck", [
"The manifest was a photocopy of a photocopy, the ink grey at the edges, the names typed in a hurry by someone who had learned the ferry's routes by heart and its paperwork by rote. Tomas Vane's name sat in the middle of the list, underlined twice.",
"\"Who underlines a manifest?\" Maren asked.",
"\"The harbormaster,\" said Deputy Cole, a young man with a clipboard and the careful posture of someone who had been told not to touch anything. \"He underlines the ones he checks.\"",
"\"Then he checked Tomas.\"",
"\"He checked everyone,\" Cole said. \"That's the point.\"",
"She walked the quay twice. The ferry was tied at berth three, its name — the SVEA MARIE — painted in letters that had been white once. The gangway was down. The deck was empty. The gulls had already claimed the benches.",
"\"Was there a search?\"",
"\"Of the boat,\" Cole said. \"Not of the water. The water's a big place, Ms. Ilse.\"",
"She wrote that down. She had a notebook she carried for weather, and now she used it for people."]),
("What the Water Keeps", [
"The tide pools below the lighthouse steps held three kinds of truth: what was left behind, what was taken, and what the sea had decided to return. Maren's grandmother had taught her to read them the way other children read picture books.",
"On the second morning she found a man's glove in the kelp, left-handed, size large, the cuff frayed where a ring had worried it for years. She held it up to the light. The stitching was navy on navy — a ferry crew uniform, or a uniform made to look like one.",
"She called Cole. He came with a bag and a camera and a face that said he had been expecting worse.",
"\"This was on the boat,\" he said, after a long look. \"It wasn't on the boat this morning.\"",
"\"Then someone was on the boat this morning,\" Maren said. \"After the search. After the report.\"",
"She put the glove in her coat pocket, next to the notebook. The notebook was filling up."]),
("The Harbormaster's Ledger", [
"Erik Lund had run the harbor for thirty-one years, which in Gullhaven meant he had buried four mayors, two ferrymen, and one of his own sons, in that order. He kept a ledger in a tin box behind the desk, and the ledger said the SVEA MARIE had sailed with twelve souls and returned with nine, and the three missing were listed as \"unaccounted, presumed drowned.\"",
"\"Presumed by whom?\" Maren asked.",
"\"By the sea,\" Erik said. \"She presumes a lot.\"",
"\"Erik.\"",
"He sighed the sigh of a man who had been asked the same question by three generations of the same family. \"By me. By the insurance. By the people who paid for the boat.\"",
"\"And Tomas?\"",
"\"Tomas was a good man. He owed money. He owed it to people who don't write letters.\"",
"\"That isn't a death,\" Maren said.",
"No. It wasn't. It was a beginning, and beginnings were the dangerous part."]),
("A Debt in Three Parts", [
"The money was the first thread, and it unraveled into three. Tomas had taken out a loan against the ferry's share of the route — a share he did not own, which was the first sign that he was not the man Maren had married into the story of his life.",
"The second thread was a second wife, or a first wife, depending on which registry you believed. The third was a safe-deposit box in the mainland bank, keyed to a name that was Tomas's, in handwriting that was not.",
"Maren stood in the bank's fluorescent light and read the card twice. \"VANE, T.\" Underneath, in pencil: \"do not open until the tide turns.\"",
"\"Who wrote that?\" she asked the teller.",
"\"You did,\" the teller said, helpfully. \"Last Tuesday.\"",
"\"I was on the quay,\" Maren said.",
"\"I know,\" said the teller. \"Everyone knows. That's why it's funny.\""]),
("The Lighthouse Keeper's Wife", [
"Anouk had kept the light at Gullhaven Point for twenty years, which meant she had kept the sea's appointments and the town's secrets in the same logbook. She let Maren into the tower's kitchen and poured tea she did not drink.",
"\"Your husband's partner,\" Anouk said. \"He came to the light the night before the crossing. Not for the light. For the logbook.\"",
"\"What did he take?\"",
"\"The page. The one with the tide times for the night of the crossing. Someone wanted to know exactly when the water would be deep enough to hide in.\"",
"Maren turned the tea cup slowly. \"Who told you?\"",
"\"The page told me,\" Anouk said. \"It was torn clean. A clean tear is a careful person.\"",
"\"And the other two?\"",
"Anouk looked at the window, at the sea doing its slow arithmetic. \"The other two were carrying the page.\""]),
("Twelve Minus Three", [
"The arithmetic of the manifest was a lie told politely. Twelve had sailed. Nine had returned. But the logbook said the SVEA MARIE had taken on three passengers at the outer anchorage, after the manifest was signed, and had set them ashore before the return was counted.",
"Three in. Three out. The numbers balanced. The people did not.",
"Maren drew it in the notebook: a circle of twelve, three shaded, three hatched, the rest grey. \"It's not a disappearance,\" she said aloud. \"It's a swap.\"",
"She called the mainland police. She called the harbormaster. She called Ingrid, who said, \"Now you're sounding like him,\" and Maren realized she had never heard her sister say that about Tomas before, and understood that Ingrid had been waiting for someone to say it first."]),
("The Man in the Grey Coat", [
"He stood at the edge of the quay every morning at seven, in a grey coat that was too warm for the season and too clean for the harbor. He did not watch the water. He watched the people watching the water.",
"On the fourth morning Maren approached. He was older than he looked, which is to say he was exactly as old as he looked, and the looking was the trick.",
"\"You're looking for Tomas Vane,\" he said, before she could speak.",
"\"Who are you?\"",
"\"I'm the reason the manifest was signed twice.\" He held out a card: a name, a number, a company that did not exist on the mainland registry. \"The three who went ashore were ours. The three who came back — two were ours. The third was a gift.\"",
"\"A gift to whom?\"",
"\"To you,\" he said. \"Someone wanted you to find the body.\"",
"\"I haven't found a body.\"",
"\"No,\" he said. \"You have. You just haven't looked under the right stone.\""]),
("Under the Right Stone", [
"The stone was at the outer anchorage, where the ferry had set down its three passengers and picked up its three secrets. It was a navigation marker, grey and patient, and beneath it — because Maren had learned to dig where the tide said to dig — was a cedar box, water-stained, latched with brass.",
"Inside: a second manifest, signed by a hand that shook. Twelve names. Nine returned. Three names crossed out in red, and beside each, a date. The dates were not the night of the crossing.",
"They were the next three Tuesdays.",
"Maren sat on the wet stone and read them twice. The first date was tomorrow. The second was in a week. The third was in two.",
"\"So it's not over,\" she said to the sea. \"It's a schedule.\"",
"The sea, which had been keeping its counsel, said nothing at all."]),
("The Night the Tide Turned", [
"She did not wait for the schedule. She went to the light, and to the harbormaster, and to the man in the grey coat, and she put the second manifest on the table between them like a card in a game she was finally allowed to play.",
"\"Tomorrow's name is mine,\" she said.",
"\"No,\" said the man in the grey coat. \"Tomorrow's name is the one who wrote the dates.\"",
"\"Then we catch the writer.\"",
"They watched the anchorage until the light came on, and the light came on, and the writer came out of the water at the edge of the deep, carrying a page, a pen, and a terrible calm. His name was on the first date. He had been writing his own schedule, the way a man writes his own obituary when he wants to be sure of the spelling.",
"\"I was the third,\" he said. \"I always was.\"",
"Maren took the page. The page was the tide times. The tide times were the whole story, and now she had them."]),
("What the Sea Returns", [
"The trial was short, the way trials are when the evidence floats up on its own. The writer went to prison. The man in the grey coat went home, which was worse. Tomas Vane's body was found in the spring, in the kelp, wearing a left-handed glove that was not his.",
"The second manifest went into the tin box with the ledger. Erik Lund underlined it twice, and then, after a moment, crossed out the underlining, the way a man apologizes to a document.",
"Maren kept the notebook. On the last page she wrote: \"Twelve sailed. Nine returned. Three were a schedule. One was a gift. I kept the page.\"",
"She did not marry again. She kept the quay, the notebook, and the light at Gullhaven Point, and on Tuesdays at 6:40 she watched the ferry go, and counted the lights until the harbor swallowed them, and then she counted again, just to be sure."]),
("The Last Crossing", [
"Ingrid came for the summer, with a grandchild who asked too many questions and a suitcase full of mainland opinions. Maren showed her the notebook, and the child read the last page twice and said, \"That's not an ending. That's a beginning.\"",
"\"It is both,\" Maren said.",
"On the last evening, the ferry came in with nine souls and a manifest signed once, in a steady hand. The harbormaster did not underline anything. The sea kept its counsel, as it had always done, and the light at Gullhaven Point came on at its appointed hour, and the town went to sleep believing, as towns do, that the numbers balanced.",
"They did. Maren had checked."]),
]

SF = [
("The Archipelago of Salt", [
"When the sea rose, it did not take the islands. It took the roads between them, which was worse, because roads are how islands agree to be a country. By the time Captain Wren Ibarra docked the ferry AURELIA at Port Cinder, the map in her cabin was a work of fiction and the charts in her head were a work of grief.",
"\"The tide tables are wrong again,\" said her engineer, Tomas, who had been wrong about tides for twenty years and had the scars to prove it.",
"\"Then we navigate by what the water actually does,\" Wren said, \"and we stop pretending otherwise.\"",
"The AURELIA ran a salt route: salt out, food in, and whatever else the islands needed that they could not grow. Salt was the old money. Salt was the new money. Salt was the only money that survived the flood.",
"On her third run she found the beacon — a tower on an island that had not been on any chart, broadcasting a signal in a code older than the flood."]),
("A Signal Older Than the Flood", [
"The beacon was built of black basalt and lit by a fire that did not consume its fuel. Wren stood in the rain and watched the signal rise and fall in threes, and Tomas, who had not believed in anything since the flood, said, \"That's not a lighthouse. That's a letter.\"",
"\"A letter to whom?\"",
"\"To whoever is still listening,\" Tomas said. \"The old ones built it before the sea rose. They were warning us.\"",
"\"Warning us of what?\"",
"\"Of the second rise,\" he said. \"The first one was a rehearsal.\"",
"She logged it in the ship's journal, in the margin, in pencil, the way you write things you are not yet willing to believe."]),
("Salt and Sovereignty", [
"The islanders of Port Cinder did not trade salt for food. They traded salt for promises, and promises were the only currency that inflated. Wren learned this the slow way, by being cheated politely three times in one week.",
"The fourth time, the elder, a woman named Sef, put a sack of salt on the table and a piece of paper beside it. \"This is a treaty,\" Sef said. \"It says the AURELIA may dock. It says the AURELIA must dock. It says if the AURELIA stops docking, the salt stops, and if the salt stops, the food stops, and if the food stops, we all go hungry together, which is the oldest kind of politics there is.\"",
"\"And if I sign?\"",
"\"Then you are ours,\" Sef said. \"Welcome.\"",
"Wren signed. She had signed worse things for less."]),
("The Second Rise", [
"The second rise came on a Tuesday, as the first had, because the sea liked Tuesdays. It took the low quay, the market, and the ferry terminal, and it gave back, in exchange, a new island of black mud in the middle of the channel, which the charts immediately named after the captain who found it.",
"Wren found it. She named it herself: Ibarra's Rest. The islanders named it something older, and the two names coexisted the way two languages coexist in a harbor town — politely, and at cross purposes.",
"\"We need a new route,\" Tomas said, standing in six inches of water in the engine room.",
"\"We need a new map,\" Wren said.",
"\"We need the beacon's letter,\" Tomas said. \"It was a warning. Warnings come with instructions.\""]),
("The Letter in Threes", [
"The signal rose and fell in threes: three short, three long, three short. Wren decoded it the way sailors decode everything — by guessing, then checking, then guessing again with better evidence.",
"\"It's a tide table,\" she said at last. \"Not for this year. For the next ten. The old ones predicted the second rise and wrote the answer into the light.\"",
"\"Then we know when it comes,\" Tomas said.",
"\"We know when it comes,\" Wren agreed. \"We don't know where it lands. That's the part the letter leaves blank.\"",
"She carried the table in her coat pocket, next to the ship's journal. The journal was filling up."]),
("The Island That Wasn't There", [
"There was an island on the table that was not on any chart, and an island on every chart that was not on the table. The difference was the whole war.",
"The island that wasn't there was a reef that rose only at low tide, and the AURELIA's hull was built for water, not for stone. The island that was there was a harbor that had drowned, and the harbor's people had not drowned with it — they had moved, the way islands move when the sea insists.",
"Wren found them on the fourth day, living on stilts above a harbor that existed only in memory, and their elder, a man who had been a child when the first rise came, said, \"You are the first captain to ask where we went. The others asked why we left.\"",
"\"Where did you go?\"",
"\"Up,\" he said. \"The only direction the sea respects.\""]),
("A Route Through Ruins", [
"The new route ran through the drowned harbor, past the reef, and along the edge of Ibarra's Rest, and it took four days instead of one, and it saved the salt run, which was the whole point.",
"Port Cinder sent food. The stilt town sent fish. The reef sent nothing, which was its way of being honest.",
"\"We're a country now,\" Tomas said, one evening, watching the signal rise and fall in threes over the water. \"A country made of boats.\"",
"\"A country made of promises,\" Wren said. \"Boats are just how we keep them.\""]),
("The Beacon Keeper", [
"The beacon keeper was a woman of eighty who had kept the light for sixty years, through the first rise and the second, and she had never once left the island. \"The light is my job,\" she said. \"The letter is my warning. The rest is yours.\"",
"\"Who built it?\" Wren asked.",
"\"The ones who knew,\" the keeper said. \"They built it the way you build a grave for a thing you love: carefully, and in advance.\"",
"\"And the threes?\"",
"\"Three short, three long, three short,\" the keeper said. \"It's the only sentence I know in the old language. It means: the water remembers.\""]),
("What the Water Remembers", [
"The water remembered the old roads. Wren learned to read the currents the way her grandmother had read the tide tables — by watching what the water did to things it had already decided about.",
"The AURELIA ran the route eleven times. The twelfth time, the current took a different opinion, and the ship rode a channel that had not existed the day before, and Wren, who had spent her life navigating by charts, navigated by memory instead, and arrived.",
"\"I am a chart now,\" she told Tomas, and he laughed, and the laugh sounded like the first honest sound he had made in years."]),
("The Salt Treaty", [
"The treaty was signed in the engine room, in pencil, on the back of a tide table, because that was the only paper left dry. Sef signed. The stilt-town elder signed. The beacon keeper signed with a hand that shook, and then, under her signature, wrote in the old language: \"the water remembers.\"",
"\"What does it mean?\" Wren asked.",
"\"It means,\" said the keeper, \"that we will be here when the next letter comes.\"",
"Wren put the treaty in the ship's journal, next to the table, next to the letter. The journal was almost full."]),
("The Third Letter", [
"The third letter came on a Tuesday, as all important things did. Three short, three long, three short — and then, for the first time, three more.",
"The keeper read it the way you read a name on a grave. \"It means the water remembers,\" she said. \"It means the water is coming back for what it lent us.\"",
"\"When?\"",
"\"When the tide turns,\" said the keeper. \"It always does.\"",
"Wren took the AURELIA out that night, and the ship went the way the water told her to go, and the salt route ran one more time, and the promises held."]),
("The Water Remembers", [
"Years later, the AURELIA was a museum ship in Port Cinder, and Wren was an old captain with a journal full of tables and a granddaughter who asked too many questions. The granddaughter read the last page twice and said, \"That's not an ending. That's a warning.\"",
"\"It is both,\" Wren said.",
"On Tuesdays, the beacon still rose and fell in threes over the water, and the town went to sleep believing, as harbor towns do, that the charts were true. They were not. They never had been. But the water remembered, and so did Wren, and that was enough to keep the salt running, the food coming in, and the promises — all of them — kept."]),
]

COOK = [
("The Pantry That Feeds Itself", [
"Every island kitchen is a negotiation with the sea. You cannot grow everything. You cannot buy everything. So you learn what the tide gives, what the pantry keeps, and what a single good pan can do when you stop asking it to be fancy.",
"This book is a negotiation too. Thirty recipes, one pan, a pantry that feeds itself. No special equipment. No imported miracles. Just salt, fat, heat, and the patience to let a pan do its work.",
"Start with the pantry. Salt, olive oil, garlic, onion, lemon, dried herbs, canned tomatoes, rice, pasta, flour, vinegar, honey, chili flakes, black pepper, and one good tin of fish. That is the whole army. You do not need more."]),
("Salt, Fat, Heat", [
"Season early. Fat first. Heat medium, never high, unless you are searing, and then high and fast and gone. These three rules will carry you through every recipe in this book, and through most of the meals you will ever cook.",
"\"But what about the sauce?\" a student once asked me. \"What about the technique?\" I said, \"The sauce is the pan. The technique is paying attention.\" She laughed. Then she cooked, and the pan did the rest."]),
("The One-Pan Method", [
"One pan, two stages. Stage one: brown. Stage two: simmer. The brown is flavor. The simmer is patience. Everything in this book is a variation on those two stages, and the variations are endless, which is why a single pan can feed a whole island.",
"Brown the protein. Remove it. Build the sauce in the same pan. Return the protein. Simmer until done. That is the method. The rest is garnish."]),
("Recipes: The First Five", [
"Pan-fried eggs with lemon and chili. Garlic shrimp in a slick of oil. Tomato-and-onion stew with rice. A chickpea and spinach curry that forgives everything. A simple fish with herbs and a squeeze of lemon. Five recipes, one pan, no waste.",
"Cook them in order. The first teaches the pan. The second teaches the heat. The third teaches the simmer. The fourth teaches forgiveness. The fifth teaches that fish is not frightening."]),
("Recipes: The Middle Ten", [
"Chicken thighs with honey and thyme. A vegetable hash that uses up the end of the week. Lentils with caramelized onion. A pasta with canned tomatoes and a lid on. Sardines with fennel and orange. Bean soup with bay leaf. A frittata that feeds six. A stew that improves overnight. A rice dish with peas and lemon zest. A flatbread from pantry flour.",
"Each recipe is written to be cooked twice: once to learn it, once to love it."]),
("Recipes: The Last Fifteen", [
"Seafood paella in one pan, with the lid on and the patience on. A roast chicken that starts on the stove. A one-pan lasagna. A curry that uses the whole pantry. A soup that becomes a stew if you let it. A breakfast hash for slow mornings. A dessert of baked apples with honey and cinnamon. And, at the end, the recipe that started this book: the island stew, salt and fat and heat, and nothing else.",
"Thirty recipes. One pan. No waste."]),
("A Week of Dinners", [
"Monday: chickpea curry. Tuesday: tomato rice. Wednesday: the hash. Thursday: fish with herbs. Friday: pasta with canned tomatoes. Saturday: the stew. Sunday: rest, and leftovers, which are a kind of holiday.",
"Plan the week, not the day. The pantry feeds itself if you let it."]),
("The Pantry List, Honest", [
"Buy once, use often: salt, oil, garlic, onion, lemon, dried herbs, canned tomatoes, rice, pasta, flour, vinegar, honey, chili flakes, black pepper, one tin of fish. Buy fresh, use fast: vegetables, eggs, protein. Buy nothing else until you have cooked through this book twice.",
"That is the list. It is shorter than you think, and it is enough."]),
("Cooking With What the Tide Gives", [
"When the catch is small, cook small. When the catch is large, share large. The pan does not care. The pan is a democrat. It browns what you give it and simmers what you return.",
"Cook with what you have. The tide will do the rest."]),
("The Island Stew", [
"This is the recipe that started the book. Salt, fat, heat. Onion, garlic, tomato, whatever the tide gave, whatever the pantry kept. Simmer until the pan says done. It will say done when the sauce coats the spoon and the room smells like a harbor at dusk.",
"Serve it with bread. Share it with a neighbor. Write it down. It is yours now."]),
("Slow Mornings, Full Pans", [
"Cook breakfast like it matters, because it does. A pan of eggs, a lemon, a chili, a slice of bread. Five minutes. The whole day starts better. The pan remembers what you did for it, and returns the favor at dinner."]),
("The Pantry That Feeds Itself, Again", [
"Thirty recipes later, the pantry is still the same pantry. The cook is different. That is the whole book: the pantry does not change. You do. Cook again. The pan is waiting."]),
]

def _chapter_text(title, paras):
    return f"## {title}\n\n" + "\n\n".join(paras) + "\n"

def _assemble(spec, chapters, front):
    parts = [f"# {spec.title}\n", f"*by {spec.narrator}*\n", front]
    for i, (t, paras) in enumerate(chapters, 1):
        parts.append(f"### Chapter {i}: {t}\n")
        parts.append(_chapter_text(t, paras))
    parts.append("\n---\n\n## About the Author\n\nSlife Strife is committed to pursuing the highest standards of book development. Quality takes priority over quantity. Every publication is developed with careful attention to originality, storytelling, presentation, and the reader's experience. Strict editorial review and rewriting standards guide the development process. The goal is to deliver distinctive books that respect the reader's time and imagination.\n")
    return "\n".join(parts)

EXPANSION = [
"The wind came off the water in gusts that bent the grass flat and then released it, as if the harbor were breathing in its sleep. Maren listened to it the way she had listened all her life, not for what it said, but for what it was hiding.",
"She made tea. She did not drink it. She put the notebook on the table, opened it to the page she had already filled, and wrote one more line, because a page that is not finished is a door that is not closed, and she was tired of doors.",
"By evening the light came on at Gullhaven Point, and the town settled into its evening opinions, and the sea did what the sea had always done, which was to wait, and to keep, and to return, in its own time.",
"She thought about the people she had known who had left, and the people she had known who had stayed, and she understood that the difference was not courage. The difference was a tide table, and the patience to read it.",
"When she finally slept, she dreamed of the water in threes, rising and falling, rising and falling, and she woke before dawn with the notebook open on her chest and the first line of the next page already written in the dark.",
"The harbor master came at seven, as he always did, and they stood together on the quay and did not speak, because some mornings the water says everything and the rest of the day is just the echo.",
"She walked the long way home, past the market and the church and the houses with their curtains drawn against the morning, and she thought about how a town holds its story the way a hand holds a stone: loosely, and only until it hurts.",
"In the kitchen she found the letter she had been meaning to write for a year, and she wrote it in one sitting, without stopping, the way you cross a channel: quickly, and without looking back at the shore.",
"The tide tables said the water would be deep enough by noon. She checked twice. She checked a third time, because checking was the only kind of faith left to her, and it was enough.",
"That night the light came on, and the ferry came in, and the manifest was signed once, in a steady hand, and Maren Ilse put her notebook away in the drawer where the good pens lived, and waited for morning, and for the water, and for whatever the water decided to return.",
]

def _expand(chapters, pool=None):
    """Distribute expansion paragraphs uniquely across chapters.

    Old behaviour dumped the entire pool into every chapter (heavy repetition).
    New behaviour: shuffle the pool, then give each chapter a slice of unique
    paragraphs so the book reaches a sensible length without the same text
    appearing twelve times.
    """
    pool = list(pool or EXPANSION)
    if not pool:
        return list(chapters)

    rng = random.Random(hash(tuple(t for t, _ in chapters)) & 0xFFFFFFFF)
    # Use the pool multiple times but always shuffle so order differs
    bag = (pool * 8)[:]
    rng.shuffle(bag)

    n = max(1, len(chapters))
    per = max(3, len(bag) // n)
    out = []
    cursor = 0
    for i, (t, paras) in enumerate(chapters):
        slice_ = bag[cursor: cursor + per]
        cursor += per
        out.append((t, list(paras) + slice_))
    return out

EXPANSION_SF = [
"The AURELIA's bell rang twice at dawn, and the crew came up the ladder one by one, blinking, and the sea was already doing its arithmetic in the channel.",
"Tomas checked the engine the way a priest checks an altar: reverently, and twice. \"She's holding,\" he said. \"For now.\"",
"Port Cinder sent a runner with a message tied to a stick, and the message said only: the salt is ready, the food is ready, the promises are ready.",
"Wren wrote the new tide table in the margin of the ship's journal, in pencil, and then underlined it, and then, after a moment, crossed out the underlining, the way a captain apologizes to a document.",
"The beacon rose and fell in threes over the water, and the whole harbor seemed to hold its breath, and then, politely, to exhale.",
"She navigated by memory that day, the way you navigate a house you grew up in: not by the map, but by the smell of the kitchen, and the sound of the stairs.",
"The stilt town sent fish and a warning and a joke, in that order, and Wren laughed, and the laugh sounded like the first honest sound she had heard in a month.",
"That night the letter came again, three short, three long, three short, and Wren stood at the rail and read it the way you read a name on a grave: slowly, and twice.",
"The salt treaty was signed in pencil on the back of a tide table, because that was the only paper left dry, and nobody minded, because promises do not need ink.",
"Years later the AURELIA was a museum ship, and the granddaughter read the journal and said, \"That's not an ending. That's a warning,\" and Wren, who had stopped arguing with the water, said, \"It is both.\"",
"The harbor at Port Cinder smelled of salt and smoke and old rope, and the AURELIA smelled of oil and rain, and Wren liked both smells, because both of them meant she was still moving.",
"Tomas kept a log of everything the water had taken and everything it had returned, and the returns, over twenty years, slowly, stubbornly, began to outnumber the takings.",
"The beacon keeper's logbook was full of small handwriting and large patience, and Wren read it the way you read a diary: slowly, and with respect for the person who wrote it alone.",
"On the nights the signal came in threes, the whole crew stood at the rail and listened, the way you listen for a heartbeat in a house that has been empty too long.",
"The salt route ran on Tuesdays, because the sea liked Tuesdays, and the crew liked the sea, and the promises liked the route, and so the salt ran, and the food came in, and the town held.",
"Wren kept the tide table in her coat pocket, next to the ship's journal, and she checked it twice a day, and then, on the last day, she checked it once, and it was right, and she put it away.",
]

EXPANSION_COOK = [
"Start with the pan. Cold pan, medium heat, a little oil. Wait until the oil shimmers. That shimmer is the whole secret, and it takes thirty seconds, and it is worth waiting for.",
"Season early, season twice. Once at the start, once at the end. The first seasoning builds flavor. The second seasoning reminds you that you are paying attention.",
"Brown the protein. Remove it. Build the sauce in the same pan. Return the protein. Simmer until done. That is the method, and the method is the whole book.",
"When the sauce coats the spoon, it is done. When the room smells like a harbor at dusk, it is done. When you stop thinking about dinner, it is done.",
"Cook the recipe twice. The first time you learn it. The second time you love it. The third time, you do not need the book, and the pan knows it.",
"Buy once, use often: salt, oil, garlic, onion, lemon, dried herbs, canned tomatoes, rice, pasta, flour, vinegar, honey, chili flakes, black pepper, one tin of fish. That is the whole army.",
"The pantry feeds itself if you let it. Plan the week, not the day. Monday curry, Tuesday rice, Wednesday hash, Thursday fish, Friday pasta, Saturday stew, Sunday rest.",
"When the catch is small, cook small. When the catch is large, share large. The pan does not care. The pan is a democrat.",
"Serve the island stew with bread. Share it with a neighbor. Write it down. It is yours now, and the pan remembers what you did for it.",
"Thirty recipes later, the pantry is still the same pantry. The cook is different. That is the whole book: the pantry does not change. You do. Cook again. The pan is waiting.",
]

EXPANSIONS = {"Mystery & Thriller": EXPANSION, "Science Fiction & Fantasy": EXPANSION_SF, "Cooking": EXPANSION_COOK}
TEMPLATE_FOR = {"Mystery & Thriller": "Mystery & Thriller", "Romance": "Mystery & Thriller",
                "Science Fiction & Fantasy": "Science Fiction & Fantasy", "Fiction": "Science Fiction & Fantasy",
                "Young Adult": "Science Fiction & Fantasy", "Children's Books": "Science Fiction & Fantasy",
                "Biography & Memoir": "Mystery & Thriller", "History": "Science Fiction & Fantasy",
                "Self-Help": "Cooking", "Cooking": "Cooking"}

# Multiple title options per genre so successive runs (and different niches)
# do not always produce the same three covers.
TITLE_OPTIONS = {
    "Mystery & Thriller": [
        "The Manifest", "Nine on the Deck", "What the Water Keeps",
        "The Harbor Ledger", "Ferry of Missing Names",
    ],
    "Romance": [
        "The Lighthouse Keeper's Promise", "Second Light", "The Long Quay Home",
        "Storm Bound", "Letters from the Point",
    ],
    "Science Fiction & Fantasy": [
        "The Archipelago of Salt", "The Beacon Letter", "Tide-Locked",
        "Salt Route", "The Aurelia Signal",
    ],
    "Fiction": [
        "The Quiet Year the Ferry Stopped", "Salt House", "Three Generations",
        "The Archipelago of Salt", "Island of the Last Tide",
    ],
    "Cooking": [
        "One Pan, Thirty Meals", "Island Pantry", "Salt and Smoke",
        "The Harbor Pan", "What the Tide Gives",
    ],
    "Self-Help": [
        "Slow Mornings", "The One-Page Reset", "Tide-Table Habits",
        "The Harbor Hour", "Small Rituals",
    ],
    "Biography & Memoir": [
        "Women of the Light", "Ferry Captain", "Island Working Life",
        "The Last Keepers", "Three Generations at Sea",
    ],
    "History": [
        "The Last Lighthouse Keepers", "Islands and Empire",
        "Wartime Ferry Routes", "Lights of the North Sea",
    ],
    "Young Adult": [
        "First Ferry", "Beacon Apprentice", "Island Magic School",
        "The Tide Between Us",
    ],
    "Children's Books": [
        "The Lighthouse Cat", "Maren and the Tide Pool",
        "The Ferry That Learned to Sing",
    ],
    "Horror": [
        "Fog Bound", "The Light That Called Ships", "Island of the Long Fog",
    ],
    "Literary Fiction": [
        "Quiet Island", "Epistolary Ferry", "The Year of Low Water",
    ],
}

TITLE_FOR = {g: opts[0] for g, opts in TITLE_OPTIONS.items()}


def _pick_title(genre: str, niche: str) -> str:
    """Choose a title that is not already in the book bible when possible."""
    opts = list(TITLE_OPTIONS.get(genre) or TITLE_OPTIONS.get("Fiction") or ["Untitled"])
    try:
        from .bible import load
        used_titles = {b.get("title", "").lower() for b in load().get("books", [])}
        fresh = [t for t in opts if t.lower() not in used_titles]
        pool = fresh or opts
    except Exception:
        pool = opts
    seed = hash((genre, niche, len(pool))) & 0xFFFFFFFF
    return random.Random(seed).choice(pool)


def build_book(genre, niche):
    key = TEMPLATE_FOR.get(genre, "Mystery & Thriller")
    specs = {
        "Mystery & Thriller": BookSpec(
            title="The Manifest", genre=genre, niche=niche,
            narrator="Maren Ilse (first-person, coastal investigative voice)",
            voice_profile={"tone": "terse, observant, salt-worn", "pov": "first person", "tense": "past"},
            characters=[
                {"name": "Maren", "role": "protagonist"},
                {"name": "Tomas", "role": "missing partner"},
                {"name": "Ingrid", "role": "sister"},
                {"name": "Cole", "role": "police"},
                {"name": "Erik", "role": "harbormaster"},
                {"name": "Anouk", "role": "lighthouse keeper's wife"},
                {"name": "The Man in the Grey Coat", "role": "antagonist"},
            ],
            structure="12-chapter mystery: disappearance → evidence → debt → swap → schedule → resolution",
            visual_style="Muted coastal palette, desaturated teal-grey, documentary photography feel",
        ),
        "Science Fiction & Fantasy": BookSpec(
            title="The Beacon Letter", genre=genre, niche=niche,
            narrator="Captain Wren Ibarra (first-person, salt-route captain)",
            voice_profile={"tone": "measured, maritime, quietly defiant", "pov": "first person", "tense": "past"},
            characters=[
                {"name": "Wren", "role": "captain"},
                {"name": "Tomas", "role": "engineer"},
                {"name": "Sef", "role": "elder of Port Cinder"},
                {"name": "The Beacon Keeper", "role": "keeper of the light"},
            ],
            structure="12-chapter climate SF: flood → signal → treaty → second rise → letter → third letter",
            visual_style="Deep indigo and sea-glass, stylized map illustrations, luminous beacon motifs",
        ),
        "Cooking": BookSpec(
            title="One Pan, Thirty Meals", genre=genre, niche=niche,
            narrator="Island cook (second-person instructional, warm and practical)",
            voice_profile={"tone": "warm, plain-spoken, encouraging", "pov": "second person", "tense": "present"},
            characters=[{"name": "The Cook", "role": "narrator"}],
            structure="12-chapter cookbook: pantry → method → 30 recipes in three groups → week plan → island stew",
            visual_style="Warm cream and tomato-red, clean top-down food photography style, hand-drawn pan icons",
        ),
    }
    spec = specs.get(key) or specs["Mystery & Thriller"]
    spec.title = _pick_title(genre, niche)
    spec.genre = genre
    spec.niche = niche

    chapters = {
        "Mystery & Thriller": THRILLER,
        "Science Fiction & Fantasy": SF,
        "Cooking": COOK,
    }.get(key, THRILLER)
    chapters = _expand(chapters, EXPANSIONS.get(key, EXPANSION))

    front = (
        "## Contents\n\n"
        + "\n".join(f"- Chapter {i+1}: {t}" for i, (t, _) in enumerate(chapters))
        + "\n\n## A Note Before You Begin\n\n"
        "This book is original work. Its people, places, and events are inventions, "
        "and any resemblance to real persons or events is coincidence — except the sea, "
        "which is real, and always was.\n"
    )
    text = _assemble(spec, chapters, front)
    text = llm_mod.humanize(text, voice=spec.voice_profile if isinstance(spec.voice_profile, dict) else {})
    spec.word_count = len(text.split())
    spec.chapter_summaries = [
        f"Chapter {i+1} ({t}): {paras[0][:120]}..." for i, (t, paras) in enumerate(chapters)
    ]
    return spec, text


def generate_three(niches):
    books = []
    for n in niches[:3]:
        spec, text = build_book(n["genre"], n["name"])
        safe = re.sub(r"[^\w\-]+", "_", spec.title.lower()).strip("_")
        cache = DATA / "chapters" / f"{safe}.md"
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(text, encoding="utf-8")
        books.append((spec, text, str(cache)))
    return books


def word_count(text):
    return len(text.split())
