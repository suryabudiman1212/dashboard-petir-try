-- =====================================================
-- Setup Tabel untuk Dashboard Petir Dramaga
-- Jalankan di: Supabase Dashboard → SQL Editor → New Query
-- =====================================================

-- ─── Tabel curah hujan harian (NASA CHIRPS) ─────────────────────────────────
CREATE TABLE IF NOT EXISTS rainfall_daily (
    id          BIGSERIAL PRIMARY KEY,
    date        DATE        NOT NULL UNIQUE,
    rainfall_mm NUMERIC(8,2) NOT NULL DEFAULT 0,
    source      TEXT        DEFAULT 'NASA CHIRPS',
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Index untuk query berdasarkan tanggal
CREATE INDEX IF NOT EXISTS idx_rainfall_daily_date ON rainfall_daily(date DESC);

-- Izinkan anon (public) untuk baca data (Row Level Security)
ALTER TABLE rainfall_daily ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "Allow public read" ON rainfall_daily;
CREATE POLICY "Allow public read" ON rainfall_daily
    FOR SELECT USING (true);

-- ─── Tabel mikrometeorologi harian (NASA POWER) ─────────────────────────────
CREATE TABLE IF NOT EXISTS micromet_daily (
    id          BIGSERIAL PRIMARY KEY,
    date        DATE             NOT NULL UNIQUE,
    t2m         DOUBLE PRECISION,
    t2m_max     DOUBLE PRECISION,
    t2m_min     DOUBLE PRECISION,
    rh2m        DOUBLE PRECISION,
    ws2m        DOUBLE PRECISION,
    wd2m        DOUBLE PRECISION,
    radiation   DOUBLE PRECISION,
    pressure    DOUBLE PRECISION,
    et0         DOUBLE PRECISION,
    prec_nasa   DOUBLE PRECISION,
    qv2m        DOUBLE PRECISION,
    t2m_dew     DOUBLE PRECISION,
    source      TEXT             DEFAULT 'NASA_POWER',
    created_at  TIMESTAMPTZ      DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_micromet_daily_date ON micromet_daily(date DESC);

ALTER TABLE micromet_daily ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "Allow public read micromet" ON micromet_daily;
CREATE POLICY "Allow public read micromet" ON micromet_daily
    FOR SELECT USING (true);
DROP POLICY IF EXISTS "Allow public insert micromet" ON micromet_daily;
CREATE POLICY "Allow public insert micromet" ON micromet_daily
    FOR INSERT WITH CHECK (true);
DROP POLICY IF EXISTS "Allow public update micromet" ON micromet_daily;
CREATE POLICY "Allow public update micromet" ON micromet_daily
    FOR UPDATE USING (true) WITH CHECK (true);

-- ─── Data contoh (opsional, hapus jika tidak perlu) ─────────────────────────
INSERT INTO rainfall_daily (date, rainfall_mm, source) VALUES
    (CURRENT_DATE - 6, 12.5, 'NASA CHIRPS'),
    (CURRENT_DATE - 5,  8.2, 'NASA CHIRPS'),
    (CURRENT_DATE - 4,  0.0, 'NASA CHIRPS'),
    (CURRENT_DATE - 3, 25.1, 'NASA CHIRPS'),
    (CURRENT_DATE - 2,  3.7, 'NASA CHIRPS'),
    (CURRENT_DATE - 1, 18.4, 'NASA CHIRPS'),
    (CURRENT_DATE,      5.9, 'NASA CHIRPS')
ON CONFLICT (date) DO NOTHING;

-- ─── Tabel log sensor (opsional, untuk data historis) ───────────────────────
CREATE TABLE IF NOT EXISTS sensor_log (
    id              BIGSERIAL PRIMARY KEY,
    recorded_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    temperature_c   NUMERIC(5,2),
    humidity_pct    NUMERIC(5,2),
    pressure_hpa    NUMERIC(7,2),
    wind_speed_ms   NUMERIC(5,2),
    wind_dir_deg    INTEGER,
    rainfall_mm     NUMERIC(8,2) DEFAULT 0,
    source          TEXT DEFAULT 'sensor'
);

CREATE INDEX IF NOT EXISTS idx_sensor_log_time ON sensor_log(recorded_at DESC);

ALTER TABLE sensor_log ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "Allow public read" ON sensor_log;
CREATE POLICY "Allow public read" ON sensor_log
    FOR SELECT USING (true);

-- ─── Verifikasi ─────────────────────────────────────────────────────────────
SELECT 'rainfall_daily' AS tabel, COUNT(*) AS jumlah_baris FROM rainfall_daily
UNION ALL
SELECT 'micromet_daily', COUNT(*) FROM micromet_daily
UNION ALL
SELECT 'sensor_log', COUNT(*) FROM sensor_log;
