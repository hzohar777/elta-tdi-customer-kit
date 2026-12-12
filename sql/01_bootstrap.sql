-- RECONSTRUCTED bootstrap. Run only in a NEW dedicated elta_demo database.
-- DBA must install PostGIS and PXF extensions separately using vendor guidance.
-- Run as the dedicated demo object owner, never against a shared application DB.
\set ON_ERROR_STOP on
SELECT current_database(), current_user, PostGIS_Full_Version();
CREATE TABLE IF NOT EXISTS public.live_tracks (
    track_id text,
    ts timestamptz,
    lat double precision,
    lon double precision,
    geog geography(Point,4326)
) DISTRIBUTED BY (track_id);
CREATE INDEX IF NOT EXISTS live_tracks_ts_idx ON public.live_tracks(ts);
