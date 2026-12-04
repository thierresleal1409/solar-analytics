DROP TABLE IF EXISTS analytics.dim_usina CASCADE;

CREATE TABLE analytics.dim_usina (
    sk_usina SMALLINT
        GENERATED ALWAYS AS IDENTITY
        PRIMARY KEY,

    id_usina VARCHAR(10)
        NOT NULL
        UNIQUE,

    nome_usina VARCHAR(100)
        NOT NULL,

    municipio VARCHAR(100)
        NOT NULL,

    uf CHAR(2)
        NOT NULL,

    latitude NUMERIC(9, 6),
    longitude NUMERIC(9, 6),

    potencia_instalada_kwp NUMERIC(12, 2)
        NOT NULL
        CHECK (potencia_instalada_kwp > 0),

    potencia_inversores_kw NUMERIC(12, 2)
        NOT NULL
        CHECK (potencia_inversores_kw > 0),

    ilr NUMERIC(6, 4),

    quantidade_modulos INTEGER,
    potencia_modulo_wp INTEGER,
    quantidade_inversores INTEGER,

    data_conexao DATE,

    inclinacao_graus INTEGER,
    orientacao VARCHAR(20),
    classe_consumo VARCHAR(30),
    modalidade VARCHAR(50),
    status_operacional VARCHAR(30),

    criado_em TIMESTAMP
        DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO analytics.dim_usina (
    id_usina,
    nome_usina,
    municipio,
    uf,
    latitude,
    longitude,
    potencia_instalada_kwp,
    potencia_inversores_kw,
    ilr,
    quantidade_modulos,
    potencia_modulo_wp,
    quantidade_inversores,
    data_conexao,
    inclinacao_graus,
    orientacao,
    classe_consumo,
    modalidade,
    status_operacional
)
SELECT
    id_usina,
    nome_usina,
    municipio,
    uf,
    latitude,
    longitude,
    potencia_instalada_kwp,
    potencia_inversores_kw,

    ROUND(
        (
            potencia_instalada_kwp
            / NULLIF(
                potencia_inversores_kw,
                0
            )
        )::NUMERIC,
        4
    ) AS ilr,

    quantidade_modulos,
    potencia_modulo_wp,
    quantidade_inversores,
    data_conexao::DATE,
    inclinacao_graus,
    orientacao,
    classe_consumo,
    modalidade,
    status_operacional
FROM raw.usinas
ORDER BY id_usina;