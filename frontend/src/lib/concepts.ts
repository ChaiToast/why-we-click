import type { FieldGuideData } from "./api";

export const pct = (x: number | null | undefined) =>
  x === null || x === undefined ? "n/a" : `${Math.round(x * 100)}%`;

export interface Concept {
  id: string;
  name: string;
  idea: string;
  source: { cite: string; work: string };
  guess: (d: FieldGuideData) => {
    prompt: string;
    min: number;
    max: number;
    step: number;
    answer: number;
    format: (v: number) => string;
  };
  finding: (d: FieldGuideData) => string;
  hypothesis: string;
  otherExplanation: string;
  inYourLife: string;
}

/** Guess "how many in 100 beat their neighbours" for one group of videos. */
const shareGuess = (id: string, subject: string) => (d: FieldGuideData) => ({
  prompt: `Out of 100 ${subject}, how many do you think beat the uploads around them by 25% or more? For all videos it is ${Math.round(
    (d.baseline.share ?? 0) * 100
  )}.`,
  min: 0,
  max: 100,
  step: 1,
  answer: Math.round((d.groups[id].share ?? 0) * 100),
  format: (v: number) => `${v} in 100`,
});

const shareSentence = (id: string, label: string) => (d: FieldGuideData) => {
  const g = d.groups[id];
  return `${g.hits} of ${g.n} ${label} (${pct(g.share)}) beat their neighbours by 25% or more, against ${pct(
    d.baseline.share
  )} of all videos since ${d.since}.`;
};

export const CONCEPTS: Concept[] = [
  {
    id: "contrast",
    name: "Anchoring and contrast",
    idea: "The first number you see changes how you judge the next one.",
    source: {
      cite: "Tversky and Kahneman, 1974",
      work: "Judgment under uncertainty: Heuristics and biases. Science 185.",
    },
    guess: shareGuess("contrast", "videos titled like “$1 vs $1,000,000”"),
    finding: shareSentence("contrast", "“$X vs $Y” titles"),
    hypothesis:
      "Two prices side by side hand you a ready-made comparison, and the gap between them becomes the question you want answered.",
    otherExplanation:
      "These videos tend to be expensive, visual shoots. The footage and thumbnail may be doing the work, not the two numbers.",
    inYourLife:
      "A “was $120, now $59” tag. The very expensive bottle at the top of a wine list that makes the second one look sensible.",
  },
  {
    id: "curiosity",
    name: "The curiosity gap",
    idea: "You feel a pull when you can see there is something you don't know yet.",
    source: {
      cite: "Loewenstein, 1994",
      work: "The psychology of curiosity. Psychological Bulletin 116.",
    },
    guess: shareGuess("curiosity", "“last to”, “survive” and “24 hours” videos"),
    finding: shareSentence("curiosity", "open-ended challenge titles"),
    hypothesis:
      "The title states the contest and hides the ending. The only way to close the gap is to watch.",
    otherExplanation:
      "Challenges are a flagship format. They may get bigger budgets, better editing and more promotion.",
    inYourLife:
      "An email subject line that stops mid-thought. A trailer that cuts before the answer. A progress bar stuck at 80%.",
  },
  {
    id: "salience",
    name: "Big numbers and salience",
    idea: "Vivid details grab attention, and we assume that what grabbed us is what mattered.",
    source: {
      cite: "Taylor and Fiske, 1978",
      work: "Salience, attention, and attribution. Advances in Experimental Social Psychology 11.",
    },
    guess: shareGuess("salience", "videos with a dollar figure or “million” in the title"),
    finding: (d) =>
      `${shareSentence("salience", "money titles")(d)} Head to head against a similar upload without one, the money title won ${pct(
        d.win_rates.salience?.win_share
      )} of the time, which is a coin flip.`,
    hypothesis:
      "A huge figure feels like the reason you clicked. It may be so common on this channel that it no longer stands out from the next video.",
    otherExplanation:
      "Money titles cover very different videos. A strong effect in some and a weak one in others can average out to nothing.",
    inYourLife:
      "Judging a deal by the largest number on the label. Remembering the jackpot and not the odds.",
  },
  {
    id: "reciprocity",
    name: "Reciprocity, and where it stops",
    idea: "When someone gives us something, we feel we owe something back.",
    source: {
      cite: "Gouldner, 1960",
      work: "The norm of reciprocity. American Sociological Review 25.",
    },
    guess: shareGuess("reciprocity", "giveaway and donation videos"),
    finding: shareSentence("reciprocity", "titles about giving, donating or surprising"),
    hypothesis:
      "Reciprocity is about receiving. Watching a stranger receive is a different thing, and “I gave away…” may promise a warm moment with no suspense. A real principle can still be the wrong explanation.",
    otherExplanation:
      "Many of these are charity videos, made for reasons other than views, and several come from one period of the channel.",
    inYourLife:
      "The free sample at the supermarket. The free guide that arrives a day before the sales email.",
  },
  {
    id: "helping",
    name: "Does helping more people win?",
    idea: "One person in need often moves us more than a large number of them.",
    source: {
      cite: "Small, Loewenstein and Slovic, 2007",
      work: "Sympathy and callousness. Organizational Behavior and Human Decision Processes 102. A study of donations, not clicks.",
    },
    guess: (d) => ({
      prompt:
        "Videos about helping people or animals, such as curing blindness or building wells: what is their typical score? 1.00 means the same as the uploads around them.",
      min: 0.2,
      max: 2,
      step: 0.01,
      answer: d.groups.helping.median_rpi ?? 1,
      format: (v) => `${v.toFixed(2)}x`,
    }),
    finding: (d) =>
      `Helping videos have a typical score of ${d.groups.helping.median_rpi?.toFixed(2)}x, and ${
        d.helping.below_year_median
      } of ${d.groups.helping.n} drew fewer views than the middle video of their year. Naming a crowd did not rescue them: titles with a count of 100 or more scored ${d.helping.counted.median_rpi?.toFixed(
        2
      )}x (${d.helping.counted.n} videos), the rest ${d.helping.uncounted.median_rpi?.toFixed(2)}x (${d.helping.uncounted.n}). Their view counts can look huge because the channel grew. Only ${d.groups.helping.hits} of ${d.groups.helping.n} beat their neighbours by 25% or more, against ${pct(
        d.baseline.share
      )} of all videos.`,
    hypothesis:
      "A title like “1,000 blind people see for the first time” tells you the ending, so there is no gap left to close. It can be admired without being clicked.",
    otherExplanation:
      "Many are made to do good more than to win views, and a serious subject may put off people who came for a contest. This also says nothing about how much good they did.",
    inYourLife:
      "A charity appeal built on a huge statistic. A product page that boasts of a million users and shows you none of them.",
  },
  {
    id: "exposure",
    name: "Mere exposure",
    idea: "Seeing something again and again tends to make us like it more.",
    source: {
      cite: "Zajonc, 1968",
      work: "Attitudinal effects of mere exposure. Journal of Personality and Social Psychology 9.",
    },
    guess: shareGuess("exposure", "videos that mention Feastables, the channel's chocolate brand"),
    finding: shareSentence("exposure", "videos mentioning Feastables"),
    hypothesis:
      "Each mention makes the brand a little more familiar, so the bar on the shelf feels like a safe pick. Views cannot test that: it would take surveys or sales by exposure.",
    otherExplanation:
      "Retail placement, price and product changes can all drive sales with no help from familiarity.",
    inYourLife: "Choosing the brand you recognise from a shelf of ones you don't.",
  },
  {
    id: "parasocial",
    name: "Parasocial trust",
    idea: "We can feel we know someone who has never heard of us.",
    source: {
      cite: "Horton and Wohl, 1956",
      work: "Mass communication and para-social interaction. Psychiatry 19.",
    },
    guess: (d) => ({
      prompt:
        "Videos that push the creator's own brands: what is their typical score? 1.00 means the same as the uploads around them.",
      min: 0.5,
      max: 1.5,
      step: 0.01,
      answer: d.groups.parasocial.median_rpi ?? 1,
      format: (v) => `${v.toFixed(2)}x`,
    }),
    finding: (d) =>
      `Own-brand videos have a median score of ${d.groups.parasocial.median_rpi?.toFixed(2)}x (${d.groups.parasocial.n} videos). Sponsor-only videos have ${d.sponsor.median_rpi?.toFixed(2)}x (${d.sponsor.n}). Neither is far from typical.`,
    hypothesis:
      "Trust in a creator may carry over to what they sell. That is a claim about buying, and view counts say nothing about buying.",
    otherExplanation:
      "Own brands and sponsors appear in different years and formats, so the two groups are not like for like.",
    inYourLife:
      "Buying from a podcaster because it feels like a friend's recommendation, though it is a paid placement or their own shop.",
  },
  {
    id: "survivorship",
    name: "Survivorship bias",
    idea: "Study only the winners and whatever they share looks like the secret.",
    source: {
      cite: "Wald, 1943",
      work: "A method of estimating plane vulnerability based on damage of survivors. Statistical Research Group.",
    },
    guess: (d) => ({
      prompt: `Of the ${d.survivorship.top_n} most viewed videos since ${d.since}, how many have a dollar figure or “million” in the title?`,
      min: 0,
      max: d.survivorship.top_n,
      step: 1,
      answer: d.survivorship.top_with_money,
      format: (v) => `${v} of ${d.survivorship.top_n}`,
    }),
    finding: (d) =>
      `${d.survivorship.top_with_money} of the top ${d.survivorship.top_n} do (${pct(
        d.survivorship.top_with_money / d.survivorship.top_n
      )}), against ${pct(d.survivorship.all_with_money / d.survivorship.all_n)} of all videos. Looks like a secret. Yet head to head against similar uploads, money titles won ${pct(
        d.win_rates.salience?.win_share
      )} of the time.`,
    hypothesis:
      "We read lists of winners and copy what they have in common without checking how many losers had it too.",
    otherExplanation:
      "The most viewed videos cluster in years when money titles were common, so the period explains part of the gap.",
    inYourLife:
      "“Habits of successful founders.” Fund adverts that show only the funds that are still open.",
  },
  {
    id: "confounding",
    name: "Correlation and confounding",
    idea: "Two things can move together because something else is driving both.",
    source: { cite: "Pearl, 2009", work: "Causality: Models, Reasoning, and Inference. Cambridge." },
    guess: (d) => ({
      prompt: `Videos that mention a brand in the first 45 seconds have a median score of ${d.preroll.median_rpi?.toFixed(
        2
      )}x, less than half of typical. “Early ads kill views.” How many videos is that figure based on?`,
      min: 1,
      max: 100,
      step: 1,
      answer: d.preroll.n,
      format: (v) => `${v} videos`,
    }),
    finding: (d) =>
      `${d.preroll.n}. This project first presented that figure as proof. Several of the videos are 2017 giveaways paid for by the sponsor, so the ad, the format and the era arrive together.`,
    hypothesis:
      "We like causes. A number with two decimal places feels settled, so we skip asking how many cases it rests on.",
    otherExplanation:
      "Most of a view count is decided by the click, before any ad is heard. The ad could still matter, but this data cannot show it.",
    inYourLife:
      "“People who eat breakfast are healthier.” “Our customers who use the app spend more.”",
  },
];
