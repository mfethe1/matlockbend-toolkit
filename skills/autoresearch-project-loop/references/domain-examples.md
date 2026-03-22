# Domain Examples

## Trading
Map the loop like this:
- specialists -> macro, sector, factor, event, risk agents
- orchestrator -> CIO / portfolio construction layer
- score function -> Sharpe, drawdown-adjusted return, hit rate, calibration, regret
- evaluation window -> rolling trading days
- keep/revert -> retain only changes that improve risk-adjusted outcomes

## Growth / outreach
Map the loop like this:
- specialists -> ICP research, pain extraction, copywriter, objection mapper, channel selector
- orchestrator -> campaign planner / sender / sequence router
- score function -> reply rate, qualified response rate, meeting-booked rate, unsubscribe / complaint rate
- evaluation window -> fixed send volume or time window
- keep/revert -> retain only changes that improve conversion without violating guardrails

## QA / release gating
Map the loop like this:
- specialists -> auth QA, UX QA, performance QA, security QA, regression QA
- orchestrator -> release gate / severity synthesizer
- score function -> escaped defects, false negative rate, false positive rate, time to root cause
- evaluation window -> deploys or sprint windows
- keep/revert -> retain only changes that improve catch quality without flooding noise

## Reliability / ops
Map the loop like this:
- specialists -> detector, triager, root-cause finder, fix recommender, rollback planner
- orchestrator -> incident commander
- score function -> MTTR, false alert rate, recurrence rate, rollback rate, user-visible downtime
- evaluation window -> incidents per week or service period
- keep/revert -> retain only changes that reduce incidents or accelerate safe recovery

## Research pipelines
Map the loop like this:
- specialists -> source collector, summarizer, contradiction finder, thesis builder, skeptic
- orchestrator -> decision memo builder
- score function -> source quality, novelty, downstream decision usefulness, factual error rate
- evaluation window -> project cycle or weekly research cadence
- keep/revert -> retain only changes that improve useful insight density and correctness
