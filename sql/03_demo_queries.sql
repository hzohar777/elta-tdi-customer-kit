-- Optional psql-only analytical walkthrough after a successful local load.
-- No writes, external data sources or internet access.
\set ON_ERROR_STOP on
BEGIN READ ONLY;
SET LOCAL statement_timeout = '10min';

-- Zone incursion: count observations intersecting each synthetic polygon.
SELECT z.zone_id, z.name, count(*) AS incursions
FROM public.track_points t
JOIN public.zones z ON ST_Intersects(t.geog::geometry, z.geom)
GROUP BY z.zone_id, z.name ORDER BY z.zone_id;

-- Closest point of approach for tracks within 25 km of SNS-01.
SELECT t.track_id, t.class_code, min(ST_Distance(t.geog, s.geog)) AS cpa_m
FROM public.track_points t, public.sensor_sites s
WHERE s.sensor_id = 'SNS-01' AND ST_DWithin(t.geog, s.geog, 25000)
GROUP BY t.track_id, t.class_code ORDER BY cpa_m LIMIT 10;

-- Correlation can be expensive at presentation scale; start with smoke.
SET LOCAL optimizer = off;
WITH matched_tracks AS (
    SELECT DISTINCT t.track_id FROM public.track_points t
    WHERE EXISTS (
        SELECT 1 FROM public.coop_points c
        WHERE ST_DWithin(t.geog, c.geog, 500)
          AND abs(extract(epoch FROM t.ts - c.ts)) <= 120
    )
)
SELECT
    (SELECT count(DISTINCT track_id) FROM public.track_points) AS total_tracks,
    (SELECT count(*) FROM matched_tracks) AS matched_tracks;
COMMIT;
