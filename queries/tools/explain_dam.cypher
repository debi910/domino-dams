// Why is dam $id flagged (or not)? The NID fields the screen used, each outgoing and incoming link with its
// screen result, documented failures, and the build that produced the graph.
MATCH (d:Dam {id: $id})
OPTIONAL MATCH (d)-[o:FLOWS_TO]->(dn:Dam)
OPTIONAL MATCH (up:Dam)-[i:FLOWS_TO]->(d)
OPTIONAL MATCH (d)-[f:FAILED_IN]->(e:Event)
OPTIONAL MATCH (run:Run)
RETURN d {.id, .name, .state, .county, .river, .hazard, .condition, .storage_af, .normal_storage_af, .max_storage_af,
          .height_ft, .height_source, .primary_type, .embankment, .release_af, .flood_room_af, .flood_room_note,
          .max_discharge_cfs, .da_sqmi, .snap_quality, .snap_m, .buildings_10km, .year_completed, .eap} AS dam,
       collect(DISTINCT CASE WHEN dn IS NULL THEN NULL ELSE {to: dn.id, to_name: dn.name, to_hazard: dn.hazard, river_km: o.river_km,
               travel_h: o.travel_h, p_overwhelm: o.p_overwhelm, vol_check: o.vol_check, peak_check: o.peak_check,
               q_arrive_cms: o.q_arrive_cms, q_spill_dn_cms: o.q_spill_dn_cms, placement: o.placement} END) AS downstream_links,
       collect(DISTINCT CASE WHEN up IS NULL THEN NULL ELSE {from: up.id, from_name: up.name, from_hazard: up.hazard,
               river_km: i.river_km, p_overwhelm: i.p_overwhelm} END) AS upstream_links,
       collect(DISTINCT CASE WHEN e IS NULL THEN NULL ELSE {event: e.name, source: f.source} END) AS documented_failures,
       run {.nid_snapshot, .nid_sha256, .river_network, .code_commit, .seed, .scenario} AS provenance
