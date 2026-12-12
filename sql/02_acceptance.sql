\set ON_ERROR_STOP on
BEGIN READ ONLY;
SELECT current_database(), current_user, version();
SELECT extname, extversion FROM pg_extension ORDER BY extname;
SELECT 'track_points' AS object, count(*) FROM public.track_points
UNION ALL SELECT 'coop_points', count(*) FROM public.coop_points
UNION ALL SELECT 'zones', count(*) FROM public.zones
UNION ALL SELECT 'sensor_sites', count(*) FROM public.sensor_sites;
SELECT count(DISTINCT track_id) AS distinct_tracks FROM public.track_points;
SELECT count(*) AS invalid_coordinates FROM public.track_points
 WHERE lat NOT BETWEEN -90 AND 90 OR lon NOT BETWEEN -180 AND 180 OR geog IS NULL;
SELECT count(*) AS invalid_zones FROM public.zones WHERE NOT ST_IsValid(geom);
SELECT count(*) AS indexed_columns FROM pg_indexes
 WHERE schemaname='public' AND indexdef ILIKE '%gist%';
COMMIT;
