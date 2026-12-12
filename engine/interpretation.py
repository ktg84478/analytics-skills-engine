"""Deterministic interpretation context; narrative generation belongs to the agent."""
import math

SECTIONS = [
    'executive_summary', 'key_findings', 'business_implications',
    'recommendations', 'supporting_evidence', 'limitations', 'follow_up_analysis',
]
RULES = {
    'geo-incrementality': ('Marginal randomized budget effect conditional on documented design; placebo precision is not calibrated power; assignment p-value is not a slope test.', 'Review design and compliance; scale only within tested range after validation and uncertainty review.', 'geo-incrementality'),
    'reach': ('Observed deduplicated reach, not causal lift.', 'Compare directional overlap with campaign goals.', 'reach-contribution'),
    'reach-contribution': ('Historical Shapley allocation; not marginal ROI or saturation proof.', 'Investigate complementary inventory; test budget changes rather than assuming future returns.', 'reach'),
    'pacing': ('Uniform budget and run-rate projection; missing days may be incomplete.', 'Validate flight, reporting completeness and intended delivery curve before adjusting spend.', 'anomaly-detection'),
    'attribution': ('Observed path credit, not causal impact or complete conversion coverage.', 'Compare attribution models under the same lookback window.', 'attribution'),
    'forecasting': ('One-step holdout used for selection; no calibrated multi-step uncertainty.', 'Validate with rolling-origin multi-step backtests before using for commitments.', 'anomaly-detection'),
    'anomaly-detection': ('Heuristic flags; no statistical significance or proven root cause.', 'Check ingestion, campaign changes and seasonality before escalation.', 'forecasting'),
}

def build_context(results, *, scoped_rows, campaign_id, columns, parameters):
    findings, limitations, actions, followups, unavailable = [], [], [], [], []
    def add(name, message, paths, values):
        findings.append({'skill':name,'observation':message,'evidence':[
            {'path':f'/results/{name}/metrics/{p}','value':v} for p,v in zip(paths,values)
        ]})
    derived=[]
    for name, result in results.items():
        if result['status'] != 'ok':
            unavailable.append({'skill':name,**result})
            continue
        m=result['metrics']
        limit, action, followup=RULES[name]
        limitations.append({'skill':name,'text':limit})
        actions.append({'skill':name,'conditional_action':action})
        followups.append({'after_skill':name,'skill':followup,'requires_compatible_inputs':True})
        if name in ('reach','reach-contribution'):
            add(name,'Observed household union.',['total_reach','excluded_rows'],[m['total_reach'],m['excluded_rows']])
        if name=='reach-contribution':
            add(name,'Allocated reach reconciles to observed reach.',['allocated_reach','total_reach'],[m['allocated_reach'],m['total_reach']])
            if m.get('total_spend',0)>0:
                for i,c in enumerate(m['channels']):
                    share=c['spend']/m['total_spend']
                    index=c['shapley_share']/share if share>0 else None
                    if index is not None and not math.isfinite(index): index=None
                    derived.append({'skill':name,'channel':c['channel'],'spend_share':share,'reach_share':c['shapley_share'],
                                    'reach_efficiency_index':index,'formula':'shapley_share / spend_share',
                                    'evidence_paths':[f'/results/{name}/metrics/channels/{i}/spend',f'/results/{name}/metrics/channels/{i}/shapley_share',f'/results/{name}/metrics/total_spend']})
        elif name=='geo-incrementality':
            keys=['planned_incremental_spend','pair_count','placebo_abs_slope_p95'] if m['mode']=='plan' else ['incremental_spend','incremental_outcome','incremental_response_per_dollar','response_per_dollar_ci95','paired_assignment_randomization_p_value','nonpositive_treatment_geo_count']
            add(name,'Proposed geo budget design.' if m['mode']=='plan' else 'Modeled marginal response to a randomized geo spend increase.',keys,[m[k] for k in keys])
            for caveat in m['limitations']:
                limitations.append({'skill':name,'text':caveat})
        elif name=='pacing':
            add(name,'Observed versus uniform planned delivery; projection is separate.',['actual_spend','expected_spend','pacing_index','projected_spend','observed_days','elapsed_days'],[m[k] for k in ['actual_spend','expected_spend','pacing_index','projected_spend','observed_days','elapsed_days']])
            if m['observed_days']<m['elapsed_days']:
                limitations.append({'skill':name,'text':'Observed days are fewer than elapsed days; confirm missing delivery records before acting.'})
        elif name=='attribution':
            add(name,'Observed conversion path coverage.',['total_input_conversions','attributed_conversions','unattributed_conversions'],[m[k] for k in ['total_input_conversions','attributed_conversions','unattributed_conversions']])
        elif name=='forecasting':
            add(name,'Baseline selected on one-step holdout.',['model','holdout_mae','holdout_days'],[m[k] for k in ['model','holdout_mae','holdout_days']])
        elif name=='anomaly-detection':
            add(name,'Heuristic anomaly flags, not confirmed incidents.',['flag_count','unscored_zero_mad_days'],[m['flag_count'],m['unscored_zero_mad_days']])
    cross=[]
    ok={k:r['metrics'] for k,r in results.items() if r['status']=='ok'}
    if 'reach' in ok and 'reach-contribution' in ok:
        match=ok['reach']['total_reach']==ok['reach-contribution']['total_reach']
        cross.append({'skills':['reach','reach-contribution'],'check':'household_union','status':'match' if match else 'mismatch',
                      'instruction':'Never sum these reach totals.' if match else 'Investigate identity or scope discrepancy before combining findings.',
                      'evidence_paths':['/results/reach/metrics/total_reach','/results/reach-contribution/metrics/total_reach']})
    if 'pacing' in ok and 'reach-contribution' in ok:
        cross.append({'skills':['pacing','reach-contribution'],'status':'scope_confirmation_required','instruction':'Pacing filters flight/as-of dates; reach contribution uses all scoped rows. Confirm matching dates, grain and currency before comparing spend or allocating budget.'})
    if 'forecasting' in ok and 'anomaly-detection' in ok:
        cross.append({'skills':['forecasting','anomaly-detection'],'status':'context_only','instruction':'Both use the same value mapping. Anomaly flags are not forecast errors; investigate source completeness and seasonality.'})
    if campaign_id is None:
        limitations.append({'skill':'scope','text':'No campaign filter; all source rows are in scope. Confirm that combining campaigns is intentional.'})
    return {'contract_version':'1.0.0','sections':list(SECTIONS),'scope':{'scoped_rows':scoped_rows,'campaign_id':campaign_id,'column_mappings':columns,'supplied_parameters':parameters},
            'evidence_findings':findings,'derived_reach_efficiency':derived,'limitations':limitations,'conditional_actions':actions,'follow_up_skills':followups,
            'unavailable_skills':unavailable,'cross_skill_checks':cross,
            'narrative_instruction':'Use all seven sections. Cite metric paths; separate observed facts from hypotheses, projections and recommendations. Never infer causal lift from delivery or attribution; geo experiments require documented validity and conditional interpretation. If no successful skills, explain blockers; no performance recommendations.'}
