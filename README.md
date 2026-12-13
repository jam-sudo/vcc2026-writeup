# How I predicted gene knockdown responses in the 2026 Virtual Cell Challenge

By [Jae Min Yoon](https://github.com/jam-sudo) · Individual entry **Jae**

I predicted the effects of 300 gene knockdowns in three new human cell lines. For each line I had only control cells.<br>
My model, P50, transferred effects from public screens and estimated RNA composition separately for the average cell and the pooled sample.<br>
**I finished 177th of 807 teams with a [final score of 0.1828](https://virtualcellchallenge.org/leaderboard).**<br>
P50 distinguished knockdowns well, but the average-response baseline beat it at identifying significantly changed genes.

[How P50 works](#how-p50-works) · [Python example](https://github.com/jam-sudo/vcc2026-writeup/blob/main/p50.py) · [Validation scores](#score-by-step) · [Final results](#final-metrics) · [What I would test next](#what-i-would-test-next)

## What I had to predict

For each anonymous cell line, Arc gave me 18,400 control cells treated with non-targeting guides, a list of 300 genes and no knockdown measurements. D, E and F were Arc’s labels for the three final cell lines. The rules allowed public and private training data.

I had to predict which *other* genes would change and by how much. Arc excluded the knocked-down gene from every metric. When testing whether it could tell knockdowns apart, the scorer excluded all 300 target genes. [Challenge design](https://arcinstitute.org/news/virtual-cell-challenge-2026-wrap-up) · [Scoring specification](https://github.com/ArcInstitute/cell-eval2/blob/ddfc5df73c997b2f113a560bd863fb068f2b453a/docs/vcc2026_metrics/vcc2026-metrics.md)

## How P50 works

All 300 final targets had measurements in at least one of my source screens. The question was how much of each response would carry over to a new cell line. [Source coverage](#data-i-used-during-the-competition)

![For one knockdown, P50 combines public measurements with 18,400 control cells from a new line. The average-cell and pooled profiles jointly determine the counts in 400 cells across 18,533 genes.](p50-pipeline.svg)

1. For each target, I estimated how RNA levels changed relative to controls in each public screen that measured the knockdown. I averaged the available evidence gene by gene, giving the three CD4 donors the weight of one source between them.
2. I applied the transferred effects to each destination line’s control profile. I predicted the average cell’s RNA composition separately from each gene’s share of the pooled RNA. Cells with more RNA contribute more to the pooled profile. For the average cell, I adjusted the transferred log ratios with an offset estimated from those controls.
3. To adjust the pooled profile, I set the overall effect size using each line’s controls, estimated a correction with a rank-16 ridge regression fitted on source screens, and removed effects along the 20 strongest patterns of variation in the destination’s own controls.
4. For each knockdown I sampled sequencing depths from the destination’s controls and drew RNA counts for 400 cells, varying their composition with depth. I redistributed integer counts among the cells so each gene’s total matched the rounded pooled prediction. Across three lines and 300 knockdowns per line, I submitted **360,000 cells by 18,533 genes**.

[Run the two profile calculations in Python](https://github.com/jam-sudo/vcc2026-writeup/blob/main/p50.py) with `python p50.py` and NumPy. The example checks the projection and the depth calculation on synthetic data. The training pipeline and submission files are private.

<details markdown="1">
<summary>What the ridge learned and how I generated two depth profiles</summary>

I used `F(q) = log(1 + 50,000 q)` element by element, where *q* is a vector of gene fractions.

**Average-cell offset.** For each eligible gene except the knockdown gene, I added `log(mean per-cell fraction / pooled fraction)` to its transferred log ratio. I computed both fractions from the new line’s controls on the same set of supported genes.

**Residual fit.** Each training row paired a source screen or donor with one knockdown. I estimated the effect from the other source groups, excluding the entire group I was predicting. The input matrix held 3,584 rows (7 × 512) of transferred log ratios on 7,388 shared genes. I centred each donor’s rows, projected them onto 16 weighted singular vectors and scaled each component by its training root mean square.

For each output gene *g*, I fitted `β = (ZᵀWZ + 0.1 I)⁻¹ ZᵀWy` on the rows that measured it. *Z* holds the 16 scores. The weights in *W* balance groups, donors and targets, then sum to one for that gene. The response *y* is the donor-centred difference between measured and predicted pooled expression in F space. Before taking the difference I matched the measured RNA mass on the eligible genes to the centred prediction and excluded the knockdown gene. The coefficient matrix has 16 rows and 17,918 gene columns. On the final panel I excluded all 300 target genes from the correction.

**Control projection.** I normalised each control cell separately, applied F and centred each gene across cells. The rows of *V* are the top 20 right singular vectors of that 18,400 × 18,533 matrix. For pooled prediction *b* and pooled control *q₀*, I formed `d = F(b) − F(q₀)` and kept `d − (d Vᵀ) V`. I added the control profile back in F space, inverted F, set negative fractions to zero and renormalised.

**Depth split.** I sorted the 400 sampled depths into equal halves. Let *s* be the fraction of total depth in the lower half, *m* the requested average cell and *b* the adjusted pooled profile. The two profiles are `m + h` and `m − h`, where `h = (m − b) / (1 − 2s)`. Their simple mean is *m* and their depth-weighted mean is *b* before clipping. If the halves have effectively equal total depth, I use *b* for both. Otherwise I clip negative fractions and renormalise each profile before negative-binomial sampling.

The final integer adjustment enforces gene totals and can change cell depths. After the competition I held the saved depths and gene totals fixed for each group of 400 cells. In 32 of 900 groups, the requested mean fraction for at least one gene lay more than 0.1 percentage points outside its attainable range. Genes compete for space in the same cells. Checking their combined fractions brought the total to **38 of 900**.

</details>

## Why I spent submission slots on baselines

My first submission ignored the target. I fitted a negative-binomial count model to each line's controls and sampled from it for every knockdown. It scored **−0.2696** overall and −1.5226 for direction fidelity.

The official zero represented a line's *average response to knockdown*, information I could not observe in the supplied control cells. This gave me a reference for what my model had to learn and proved I could generate the full output. The sparse count file was 25.1 GB and the upload package was 3.73 GB.

With only two uploads a day, I needed to judge most ideas locally. I took a public cell line, gave the model its control cells, generated predictions and compared those with the measured knockdowns. I repeated this across lines because another draw of cells from the same experiment would tell me little about transfer.

By late September I had reserved H1 for development evaluation. Its assay chemistry matched the challenge, which made it particularly valuable when two methods disagreed.

<details markdown="1">
<summary>Why I submitted a plain average after it failed a local test</summary>

My first measured-transfer model combined K562 and primary CD4 T-cell effects and shrank them toward zero twice. It scored **0.0636**. I tried a plain average.

In a diagnostic on RPE1 cells it made different knockdowns easier to tell apart but increased error in the predicted effects. It passed my first selection test on H1 cells, then failed my test on the generated counts because the raw expression error rose too much in every context I checked.

I used one of my two daily submission slots to find out which signal mattered on the board. The plain average scored **0.0739**. Both entries still had zero on the scaled expression-error metric, so that metric concealed the deterioration I had seen locally.

</details>

<details markdown="1">
<summary>How much did redrawing the cells change the score?</summary>

I needed an estimate of how much a score could move simply by redrawing the cells. I spent two more slots repeating the same early recipe. Its three scores were **0.1028, 0.0993 and 0.0988**. That spread supported keeping my provisional threshold. I generally wanted an improvement of 0.005 and a repeat at another seed. Later, several of my best-scoring entries differed by much less.

</details>

## Which measurements I trusted

One of my cleanest gains came from changing the baseline to which I applied the effects. I pooled the RNA counts from all supplied control cells to estimate each line's expression profile. I held the effects, generator and seed fixed. The validation score rose by **0.0161**, to **0.0900**.

<details markdown="1">
<summary>How I recovered four measured targets</summary>

Adding data took more care. On September 28, an early blend that included RPE1 and KOLF stem cells scored 0.0564, below my first transfer model. When I added KOLF again, I repaired a deployment bug that had discarded four targets measured only in KOLF.

For five apparently unmeasured targets I estimated effects from genes with similar Gene Ontology annotations. I found that four of the five actually had measurements. Their apparent ambiguity came from a current and a deprecated copy of the *same* gene identifier.

I restored the direct measurements for ELK1, RFK, S100A11 and ZNF530. Only EPHB2 still needed the fallback. That last correction gained 0.0020 in one comparison. I kept it because I could trace the identifiers.

</details>

I paused before using Xaira's Orion screen to ask the organisers about its licence. On October 2 they confirmed I could use it in the competition, and I added HCT116 and HEK293T.

Adding Orion gained 0.0103 against the model with the repaired identifiers. In a separate submission, giving each of three CD4 donors one-third weight gained 0.0087 against the same model. I combined those changes with a small rule for genes whose promoters lie near the target. Together they took me from 0.1028 to **0.1267**. The matched comparison at a second seed also gained 0.0237. [Orion dataset and licence](https://huggingface.co/datasets/Xaira-Therapeutics/X-Atlas-Orion)

I had expected imported effects to be too large for a new line. Multiplying them by 0.6 cost **0.0275** on the board. My next scheduled test went the other way. A factor of 1.3 helped at both seeds.

Before normalisation, my model assigned zero effect to 10,528 of the 17,918 genes measured by at least one source because some screens lacked those genes. I averaged the available sources for each gene and shrank estimates outside the shared set.

The change failed my local fold-change and raw-error criteria. I tested it on the board because predicting zero across that many measured genes was a consequential assumption. The wider model gained **0.0110** and **0.0123** at the two seeds.

A later audit found that my local fold-change reading had the wrong sign on this comparison. The raw-error objection remained.

## Why generating the cells changed my score

By October 11, every submission I had made scored zero on scaled mean squared error (MSE). To understand why, I followed a group of 400 cells through the scorer. It sums their counts gene by gene, then normalises and log-transforms the pooled profile, often called *pseudobulk*.

It also estimates how much error to expect from sampling a finite number of independent cells. Two predictions with similar average effects can receive different MSE scores because of how their cells were generated. [Official expression-error calculation](https://github.com/ArcInstitute/cell-eval2/blob/ddfc5df73c997b2f113a560bd863fb068f2b453a/docs/vcc2026_metrics/vcc2026-metrics.md#2-expression-error)

I had initially ruled out relying on that deduction. On October 11 I decided to test it on the validation board and disclose how the cells were generated. By varying each cell’s composition with its sequencing depth, I could aim for a larger effect in the average normalised cell and a smaller effect in the pooled counts.

Fixing each gene’s total across 400 cells made the cells dependent on one another. The scorer still deducted estimated sampling noise as if the cells had been drawn independently. That could improve MSE even with the same predicted mean and direction. I disclosed the fixed totals and cell dependence in my submission descriptions and expanded the description of the bulk adjustments in later entries.

I submitted that generator together with a seven-parameter ridge regression that adjusted the bulk effect size for each target. The validation score rose from **0.1471 to 0.1822**, a gain of **0.0350** on the unrounded receipts. About **85% of the gain came from the MSE term**. The two changes went into one submission, so I could not measure how much either contributed on its own.

That distinction mattered on the final panel. P50 scored **0.7034** for telling knockdowns apart, **0.0135** for direction fidelity and **−0.0201** for overlap of differentially expressed (DE) genes. I needed to check the gene lists directly, even when the pooled score improved. The four DE metrics together accounted for **59.3%** of the gap to [FlowState](#what-i-learned-from-people-who-finished-ahead-of-me).

On validation, a small change in the bulk multiplier cost me **0.0302**. At 0.6 I scored 0.1926. At 0.7 I scored 0.1624 as the MSE term fell to zero.

The correction is limited by both the spread of my predictions across targets and the sampling noise estimated from predicted and measured cells. Past that allowance, increasing the spread can raise the error sharply. I would have to estimate the allowance again for the final cell lines.

<a id="score-by-step"></a>

![Twelve selected validation submissions, rising from the first transfer model at 0.0636 to P40 at 0.1945. Changing cell generation and adding a small ridge took the score from 0.1471 to 0.1822.](board-progress.svg)

*I selected entries along the path to my best validation result. Other submissions lost points, including the no-effect baseline at −0.2696 and the 0.7 bulk multiplier. Several plotted entries combine changes.*

## Where I stopped adding complexity

One idea from reading stronger validation entries did hold up. I removed the main patterns of variation in the **destination line's own control cells** from the predicted bulk effects. Removing ten such directions gained **0.0055** and **0.0060** on the board at two seeds.

Some genuine responses also lay along those control directions. I tried protecting the strongest targets, then withdrew the change when its confirmation on K562 and CD4 failed.

<details markdown="1">
<summary>Tests of protected targets, gene responses and control-cell editing</summary>

On October 25–26, during final selection, I tested protecting the strongest targets from the adjustment. My first test, which used separate control cells to anchor the estimates, failed.

A follow-up with a scoring setup I chose after that failure looked better, so I registered a confirmation on K562 and CD4, two source lines new to that experiment. The confirmation failed and I withdrew the candidate. A later check on the two Orion lines narrowly passed on its own. Combined across all four lines, the result still missed my criterion, and I closed the idea.

I tried learning when individual genes would respond. A separate predictor of differential expression improved a table-based diagnostic on RPE1, HepG2 and Jurkat. On H1, the four differential-expression metrics pulled its contribution to the local total down by **0.0594**. H1 was my closest evaluation match for the challenge assay, and I had set a requirement that it improve. I stopped before generating cells for that model.

I also tried making predictions by editing real control cells. With my effect estimates, that generator lost **0.020–0.031** to my existing generator on two H1 blocks at two seeds.

</details>

I did keep a small learned correction to the pooled profile. The entry combined centring, rank-16 ridge regression and an adjustment to restore the intended bulk amplitude. It gained **0.0012**. Increasing the number of control directions removed from ten to twenty and readjusting the amplitude gained a further **0.0007**.

Both differences were smaller than about 0.0046, which I estimated after the deadline as the least that one pair of board scores could resolve. Both changes were in my best validation submission, **P40 at 0.1945**.

<details markdown="1">
<summary>How I reconstructed P40’s validation rank</summary>

The receipt for P40 recorded **rank 319 at the moment it was scored**. Later I matched teams by their stable ID across 14 saved leaderboard snapshots, which together held 1,767 distinct teams, and took each team's best captured score. None of the snapshots captured P40 itself. Comparing its receipt with those captured bests puts 471 teams above it, an inferred rank of **472nd of 1,767**. My highest captured score was 0.1927, which ranks **481st of 1,767** on captured scores alone. The snapshots covered selected days, so none of the three is a complete ranking.

</details>

## How I chose P50 on the final panel

| Entry | What changed | Result |
|---|---|---|
| Control baseline | Same distribution for every knockdown | −0.2696 validation |
| P40 | Transferred effects, separate cell and pooled profiles, ridge correction and 20 control axes removed | 0.1945 validation |
| P49 | Recalibrated for D, E and F, capped promoter neighbours and filtered effects in E and F | Superseded |
| P50 | Lowered the pooled effect in D and damped 16 targets there | **0.1828 final** |
| C14 | Extended damping to E and F | Tested locally, never submitted |

I built a simpler baseline, Public-L1, for the [post-competition comparisons](#what-i-checked-afterwards). It used K562, three CD4 donors and KOLF.

On October 22 I received new control cells and a new list of 300 knockdowns. After the release I rechecked the lists and counted 129 targets shared with validation and 171 new ones, which matches Arc's figures.

My submission receipts showed no scores while I chose among final packages. Arc later wrote that teams could see their per-line test scores while the test board was live. My decisions used the controls, my local checks and what I had learned on the validation board. [Arc's account of the final phase](https://arcinstitute.org/news/virtual-cell-challenge-2026-wrap-up)

I started from P40, recalculating the bulk amplitude for the new panel. First I tested an offset to per-cell expression derived from the non-targeting-guide controls. With the offset alone, false differential-expression calls in three control-only trials on D fell from 10, 7 and 24 to 1, 0 and 0.

I also found that the predicted spread for D and E exceeded my estimated sampling allowance. I combined the offset with a lower shared bulk multiplier of 0.5625, then adjusted E and F separately using their controls.

I kept two later changes despite failed tests on generated counts. First, I capped the pooled abundance of expressed genes whose promoters lie within 2 kb of the target's. The cap showed a small gain during selection but failed its registered confirmation.

Then, for E and F, I filtered pooled effects by agreement between source screens about their direction, and readjusted the amplitude so the predictions kept the spread they had before filtering. I chose that filter after comparing candidates at the same predicted spread.

For P50, I gave line D more margin in two steps. First I lowered D's overall pooled-effect amplitude, aiming at 96% of my control-based estimate of the allowance. Then I picked out 16 targets in D whose predicted pooled effect was weaker than the line's median and which had an expressed gene with a nearby promoter.

For each of the 16, I multiplied the pooled-effect amplitude for the whole gene profile by **0.25**. That same factor scaled the transferred effect, the centring adjustment and the rank-16 ridge correction. I then applied the promoter cap. I left the requested average-cell profile unchanged.

Before uploading, I checked that the saved gene totals matched my rounded predictions for all 900 groups and that the E and F count blocks matched P49 byte for byte. The saved prediction used about **95.5%** of the allowance estimate in D and **99.1%** in E and F. I uploaded P50 on November 2 UTC.

Two days before the deadline I had a replacement ready. C14 extended the damping rule to E and F. In a test with a different cell generator, it passed my average-score criterion. CD4 T cells accounted for the gain and K562 lost on both draws. With that split and no direct comparison of the complete entries, **I kept P50**. It was my only entry scored on the final board.

<details markdown="1">
<summary>Final uploads and the two C14 draws</summary>

P48, the first upload carrying the E/F direction filter, waited about 12.7 hours for the server to start it. I cancelled it and resubmitted the same bytes as P49.

C14 would have extended the damping to 16 targets in E and 18 in F. Across two draws, CD4 gained about 0.0029 and 0.0018 and K562 lost about 0.0005 and 0.0011. The averages rose by 0.0012 and 0.0004. That passed the test I had registered, which allowed a loss on one line.

</details>

## What I predicted before the scores came out

On November 14 I predicted my overall rank and the order of my six scaled scores. I finished inside my top 20–40% band. I got the strongest and weakest metrics right, but my fold-change accuracy score was higher than my MSE score.

<details markdown="1">
<summary>My six pre-release forecasts and their outcomes</summary>

On November 14 I recorded six predictions. I rewrote the surrounding account after the release and kept the predictions verbatim in the middle column. Rank and metric order were my primary predictions. The absolute ranges assumed the validation and final panels had comparable scoring scales. Arc scores them against different reference data, so I treat numerical overlap as descriptive. In the forecasts, PDS is the perturbation discrimination score, which measures how well the scorer can tell knockdowns apart. LFC is log fold change, and "LFC error" is the metric I call fold-change accuracy in the results below.

| # | My November 14 forecast | What I could verify after release |
|---|---|---|
| 1 | Total 0.200; 80% interval 0.170 to 0.225 | My official score was **0.18280553**, inside the interval and 0.0172 below my point forecast. |
| 2 | Position between the top 20% and the top 40% of teams with a final entry | I finished 177th of 807 teams, inside my predicted band. |
| 3 | PDS far above the rest; reach and MSE next, within 0.05 of each other; then LFC error; fidelity and overlap lowest, each below 0.03 | I got the strongest and weakest metrics right. Reach and MSE were 0.0182 apart, but fold-change accuracy scored higher than MSE. |
| 4 | PDS 0.69–0.75; MSE 0.12–0.20; LFC error 0.11–0.15; fidelity −0.05 to +0.02; reach 0.15–0.20; overlap −0.02 to +0.01 | Four of six fell inside. Reach at 0.1435 and overlap at −0.0201 both missed their lower bounds. |
| 5 | No line's MSE score is 0, and E and F are not more than 0.05 below D | Open. My released result gives only aggregate MSE. |
| 6 | Teams whose validation best was 0.30–0.31 stay at least 0.06 above me | On November 23 I matched 8 of 25 teams in the observed band by stable team ID. All eight finished at least 0.06 ahead, with a smallest gap of 0.0856. I have no matched final score for the other 17. |

</details>

<a id="final-metrics"></a>

## Where P50 gained and lost points

Among 807 teams, I ranked **141st** in perturbation discrimination (PDS) and **164th** in predicting pooled expression (MSE). I had more trouble predicting which genes changed significantly (510th in DE overlap) and in which direction (424th in direction fidelity).

MSE was my fourth-highest scaled score but my second-best rank. I calculated each rank by sorting all 807 teams on that metric using [Arc’s unrounded final scores](https://virtualcellchallenge.org/api/leaderboard?get_final=true).

![Six scaled P50 scores. Target ranking leads at 0.7034. DE overlap is the only negative score at −0.0201.](p50-metrics.svg)

Zero represents the mean knockdown response for each cell line. One estimates the agreement between experimental replicates. DE overlap was the only metric where P50 fell below zero.

<details markdown="1">
<summary>P50 scores and ranks, P40 validation scores and scaling notes</summary>

| Scaled metric | P40 (val.) | P50 (final) | P50 rank (of 807) |
|---|---:|---:|---:|
| Target ranking (PDS) | 0.7233 | 0.7034 | 141 |
| Pooled expression error (MSE) | 0.1725 | 0.1253 | 164 |
| Fold-change accuracy (LFC) | 0.1319 | 0.1314 | 307 |
| Direction fidelity | −0.0328 | 0.0135 | 424 |
| Reach of correct directions in the ranked predictions | 0.1809 | 0.1435 | 234 |
| Overlap of genes called significantly changed | −0.0086 | −0.0201 | 510 |

P40 and P50 were scored on different panels, each with its own reference for zero. The official score averages the six scaled metrics equally across the three lines. To estimate agreement between replicates, the scorer compares two halves of the same reference data and averages over five splits.

Fold-change accuracy is a partial exception. There the scorer uses the full reference to choose the eligible genes and set the denominator, and only the two fold-change vectors come from the separate halves. The scorer clamps MSE to [0, 1] per line and floors fold-change accuracy at −6. The remaining four metrics are unclamped. [Metric definitions and scaling](https://github.com/ArcInstitute/cell-eval2/blob/ddfc5df73c997b2f113a560bd863fb068f2b453a/docs/vcc2026_metrics/vcc2026-metrics.md)

</details>

## What I learned from people who finished ahead of me

The three ranks below are from the leaderboard as it stood on November 23.

**Carson Rodrigues gave me the clearest comparison.** Carson's one-person entry stood 113th at 0.2140, **0.0312 ahead of mine**. We both had access to K562, CD4, KOLF and the public 2025 H1 screen.

In September I had reserved H1 knockdowns for development evaluation. Carson used H1 in three ways. The entry put measured H1 effects directly into the source blend, fitted the weight given to each source on H1 and trained a LightGBM model on H1 to predict the direction and confidence of each gene's response.

That is the choice I had faced, between H1 as my benchmark and H1 as training signal. I can point to the choice we made differently. Our final scores compare entire models, so they cannot tell me how many points the H1 decision was worth. [Final submission descriptions (JSON)](https://virtualcellchallenge.org/api/leaderboard?get_final=true)

Two other one-person entries took different routes. **Hosein Fooladi** (128th, 0.2051) gave each source line equal weight, restored effect sizes after averaging and used agreement across screens to allocate the pooled response by target.

**Sulgi Kim** (132nd, 0.2036) averaged five public source sets, multiplied log-fold changes by 1.45 and applied them to observed controls, adjusting gene ranks while keeping pooled counts fixed. On November 23, 114 entries ahead of me listed one person. I could tie at least one technical choice to the final entry for 22 of them. These are the entrants' descriptions.

I can show that these particular entrants and I shared particular inputs. I cannot show that the field worked from the same material. The rules allowed private training data, and a submission description does not establish what data or computing resources stood behind an entry. One-person registration tells me little about either. [Official final entries (JSON)](https://virtualcellchallenge.org/api/leaderboard?get_final=true)

The runner-up, **FlowState**, was a team of two independent researchers. By Arc's account they trained exclusively on public data, while the first- and third-placed teams drew on large in-house atlases. FlowState used 222 public datasets from 128 studies across 86 cellular contexts.

They put each experiment on a common scale relative to its controls and trained three separate predictors. The first scores how strongly each gene responds, the second sets the direction and the third sets the size. Arc also describes all three winning teams as building on measured responses carried over from other cell lines, so FlowState combined broad training with same-target transfer.

FlowState finished **0.1520** ahead of me. I calculated the DE share of that gap by summing our differences on the four DE metrics and dividing by the sum across all six. I used the unrounded scores. This comparison cannot isolate the effect of any one predictor.

During the competition I mostly asked whether an extra dataset gave me a better measurement for the *same target*. FlowState showed me another question I could have asked sooner. Could a study teach me which genes tend to respond, even when it offered little direct evidence for the particular target in front of me? [Arc's account of FlowState](https://arcinstitute.org/news/virtual-cell-challenge-2026-wrap-up)

## What I checked afterwards

I designed the experiments and chose the submissions. After the deadline I audited my local scorer against the board because it had missed the MSE collapse. The revised scorer recovered some historical differences but failed two registered tests.

<details markdown="1">
<summary>How I audited the local MSE scorer</summary>

After the deadline I revisited my local scorer. In seven retrospective comparisons, the local changes and the changes on the board agreed in sign. Their sizes ranged from 0.04 to 2.26 times the board changes.

In a larger retrospective check, the bulk setting that had cost me 0.0302 on the board moved my old local score by only +0.0010, a change too small for the local scorer to resolve. I had copied the board's bulk multiplier into the local tests and used each local panel's own MSE reference. Those choices left MSE at zero in all 120 cases in my first audit.

I rebuilt the predictions using each line's controls to set the multiplier and changed how I approximated the board's MSE scale. I matched the direction of six resolvable MSE differences, but four had helped me choose the corrections.

My last registered test examined one source-weighting change, which gave four usable metric comparisons. The revised scorer matched the board's direction on two of the four and the old scorer on one. The extra agreement was on MSE, and it disappeared when I counted four blocks of H1 cells as one biological line. These are four readings of a single change.

</details>

<details markdown="1">
<summary>Post-release model comparisons on H1 and RPE1</summary>

After the November 19 release I tested ideas from stronger entrants against Public-L1. This same-target average leaves out Orion and P50’s later adjustments.

I used two historical development panels with my local scorer, an H1 block with 64 targets and RPE1 with 300. The C14-inspired test stopped after H1. Each figure below is the change in local score from the baseline, averaged over two draws of the generated cells.

| Change tested against the public baseline | H1 block | RPE1 | Outcome |
|---|---:|---:|---|
| First broad model, trained to predict response, direction and size separately | −0.0084 | −0.0684 | Lost on both panels |
| The same model refitted after I corrected its fitting inputs | −0.0138 | −0.0707 | Lost on both panels |
| Six more screens added to the same-target average | −0.0004 | +0.0069 | Mixed, so I kept the baseline |
| Public version of C14's damping rule with a cross-study direction correction (November 21) | −0.0068 | not run | Stopped under its registered criterion |

When I audited the first model, I found that the inputs I had fitted on differed from the ones I used for prediction in their controls, masks and centring. I corrected those discrepancies and refitted with the pooled prediction at its original setting. That refit is the second row.

For the third row, finished on November 23, I added six screens to the same-target average and held the pooled prediction and the cell generator fixed. I had required improvement on both panels. The fourth row combined a public implementation of C14's damping rule with a correction for disagreement in response direction across studies.

</details>

### How many cells did I need per target?

During the competition I required 25 perturbed cells per source and target for the transfer estimate. I never tested that threshold before submitting.

On December 5 I tested a minimum of 70 in Public-L1. The mean local score across H1 and RPE1 rose from **0.1932 to 0.2037** with two draws per panel. At 50 cells, all 64 H1 targets and 300 RPE1 targets retained a measured source. At 70, one H1 target and two RPE1 targets fell back to controls. One RPE1 target also dropped out of the direction fidelity average.

I selected 70 on those same development panels, and RPE1 comes from the same study as the K562 source. I used 50 in the generation test below, which retained full target coverage.

### Did a closer match to the requested average help?

On December 11 I changed how Public-L1 distributed counts while holding gene totals and cell depths fixed. The average cell came closer to its requested composition in all 728 paired draws. The two-seed local score still fell by **0.0015 on H1** and **0.0036 on RPE1**. I kept the original generator.

The new generator also mixed counts from different synthetic cells, so the comparison could not isolate the effect of matching the mean. On both panels, cell compositions varied less and I detected more genes per cell. The scorer’s jackknife estimate of sampling noise in the predicted cells fell by 7.1% on H1 and 3.8% on RPE1 before capping. Raw MSE rose, but scaled MSE stayed at zero. Gene overlap improved while direction fidelity and reach fell.

For any set of genes on either panel, the requested mean fraction was at most **0.017 percentage points** outside its attainable range. The test left open whether redistribution would help in the 38 P50 groups where the gap exceeded 0.1 percentage points.

## Other models I tested

I gave each candidate a simpler predictor to beat. The failures below occurred at different stages, so I kept the comparison and the evaluation data alongside each result.

<details markdown="1">
<summary>Six candidates, their comparators and where I stopped</summary>

| Candidate | Why I stopped |
|---|---|
| Adaptation of Arc's perturbation model PIE | On 700 held-out CD4 target-response profiles I measured discrimination of 0.506 versus 0.538 for plain averaging, at nearly identical effect error. [PIE model](https://github.com/ArcInstitute/pie) |
| Transport of effects between cell lines | I reduced error on source data by 28%, but discrimination fell from 0.601 to 0.566. I stopped before testing on a held-out line. |
| Model that learned from sets of source responses | On four H1 blocks and two generation seeds it lost all eight comparisons against my model with twenty control axes removed and the rank-16 correction. The mean local score difference was −0.0829. |
| Shared prediction model with learned factors for each target | With those factors added, the model had 4.95% higher MSE than the learned common-head baseline on held-out target pairs from the fitting contexts. |
| Model using individual guide measurements | Four held-out biological groups all favoured the control-only predictor. The guide model's conditional MSE was 0.61% higher overall. |
| Denoising the source effects | The first set of denoisers all lost discrimination within the source line. A later K562 variant looked better on a partly reused gene panel. On transfer to Orion it lost about 0.03 in discrimination. |

</details>

## Data I used during the competition

I used public screens for every P50 source. Across seven source tables, **17,282,296 perturbed cells** passed the target and lane filters. I required at least 25 cells per target and 25 controls in each lane contributing to that target. The counts below exclude controls and include qualifying targets beyond the final panel.

| Source | Cells | Targets | Final targets |
|---|---:|---:|---:|
| K562 | 1,911,901 | 9,717 | 273 |
| CD4 donor 1 | 1,656,342 | 10,418 | 252 |
| CD4 donor 2 | 1,868,947 | 9,665 | 228 |
| CD4 donor 3 | 1,797,135 | 9,529 | 227 |
| KOLF | 2,506,637 | 11,266 | 282 |
| HCT116 | 3,233,355 | 17,582 | 287 |
| HEK293T | 4,307,979 | 17,853 | 293 |

I matched targets by stable gene ID. Coverage overlaps across sources and reaches 300 of 300 in total. The ridge correction used a separate 50-cell threshold for direct support.

<details markdown="1">
<summary>Screen access, licences and evaluation data</summary>

| Source | How I used it |
|---|---|
| Replogle et al., K562 and RPE1 · CC BY 4.0 | I fitted transfer effects on K562. I used RPE1 for development evaluation and in one early, rejected fitting trial. [Processed screens](https://doi.org/10.25452/figshare.plus.20029387) |
| Zhu, Dann et al., primary human CD4 T cells · MIT per the dataset card | I fitted effects from the three resting donors and tested how much weight to give their shared cell type. [Paper](https://doi.org/10.1016/j.cell.2026.08.002) · [Dataset card](https://virtualcellmodels.cziscience.com/dataset/genome-scale-tcell-perturb-seq) |
| KOLF2.1J iPSC CRISPRi atlas · CC BY 4.0 | I added measured knockdown responses from induced pluripotent stem cells. [Figshare release](https://doi.org/10.25452/figshare.plus.27261219) |
| Xaira Therapeutics, X-Atlas/Orion · CC BY-NC-SA 4.0 | I used HCT116 and HEK293T in the competition after the organisers' confirmation. [Dataset release](https://huggingface.co/datasets/Xaira-Therapeutics/X-Atlas-Orion/tree/53a5bc98d49247bcf967500292575c3d3602de31) |
| Arc's 2025 H1 human embryonic stem cells · CC0 1.0 | I used the knockdowns for development evaluation and model selection. My transfer estimator did not fit their effects. [Virtual Cell Atlas](https://arcinstitute.org/tools/virtualcellatlas) |
| Nadig et al., HepG2 and Jurkat | I used these separate public screens for development evaluation. Arc later identified Jurkat as one of the validation cell lines. [GEO deposit](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE264667) · [Challenge release](https://arcinstitute.org/news/virtual-cell-challenge-2026-wrap-up) |
| Arc's 2026 control cells and target lists | I used the controls and target list supplied for each panel as prediction inputs. [Challenge datasets](https://virtualcellchallenge.org/datasets) |

</details>

## What I would test next

1. **Calibrate MSE in the first week.** I would vary the size of the pooled effects while keeping the transferred effects and generator fixed, then score the saved counts. I would check whether my local scorer predicts where the validation MSE falls to zero before using it to choose a model.
2. **Compare two uses of H1.** I would reserve a fresh cell line before fitting anything. In one model I would use H1 for development evaluation as I did here. In the other I would add its measured effects to the source average. I would compare both on the reserved line with the same generator.
3. **Test the source cell minimum (`min_cells`).** I would compare 25, 50 and 70 cells per target on a fresh panel and record which targets lose their last measured source at each threshold. I would score the full panel and the targets covered at all three thresholds to see how much coverage changes the result.
4. **Predict which genes change.** I would train a model on public screens to rank genes by their chance of changing after a knockdown. On a held-out line I would compare it with ranking by transferred effect size alone, then check whether any gain in DE Overlap survives cell generation without losing discrimination between knockdowns.

---

[Jae Min Yoon on GitHub](https://github.com/jam-sudo) · [Python example](https://github.com/jam-sudo/vcc2026-writeup/blob/main/p50.py) · [Score chart code](https://github.com/jam-sudo/vcc2026-writeup/blob/main/make_figure.py)
