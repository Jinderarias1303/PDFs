CREATE TABLE Solicitudes (
    id VARCHAR(255) PRIMARY KEY, -- El tipo de dato debe coincidir con 'nosolicitud' en las otras tablas
    nombre_solicitud TEXT,
    fecha_creacion DATE
    -- Otros campos relevantes de la solicitud pueden ser añadidos aquí
);


-- 2. Definición de la Tabla: CultivoProyecto
-- Almacena información relacionada con los cultivos incluidos en los proyectos asociados a solicitudes de crédito.
CREATE TABLE CultivoProyecto (
    id BIGINT PRIMARY KEY,
    nosolicitud VARCHAR(255) NOT NULL,
    cultivo VARCHAR(255),
    has_nuevas DOUBLE PRECISION,
    has_actuales DOUBLE PRECISION,
    fecha_siembra DATE,
    periodo VARCHAR(50),
    rendimiento VARCHAR(255)
);


-- 3. Definición de la Tabla: InventarioPecuario
-- Almacena información sobre los activos pecuarios por solicitud de crédito.
CREATE TABLE InventarioPecuario (
    id BIGINT PRIMARY KEY,
    nosolicitud VARCHAR(255) NOT NULL,
    tipo_inventario VARCHAR(255),
    categoria VARCHAR(255),
    periodo VARCHAR(50),
    valor DOUBLE PRECISION
);


-- 4. Definición de la Tabla: CostosDirectos
-- Almacena los valores de inversión en costos directos por solicitud de crédito.
CREATE TABLE CostosDirectos (
    id BIGINT PRIMARY KEY,
    nosolicitud VARCHAR(255) NOT NULL,
    tipo_costo VARCHAR(255),
    categoria VARCHAR(255),
    periodo VARCHAR(50),
    valor DOUBLE PRECISION
);


-- 5. Definición de la Tabla: PlanAmortizacion
-- Contiene el detalle de los pagos realizados en el plan de amortización de un crédito.
CREATE TABLE PlanAmortizacion (
    id BIGINT PRIMARY KEY,
    nosolicitud VARCHAR(255) NOT NULL,
    fecha_pago DATE,
    valor_desembolsado DOUBLE PRECISION,
    saldo_inicial DOUBLE PRECISION,
    amortizacion_capital DOUBLE PRECISION,
    pago_intereses DOUBLE PRECISION,
    saldo_final DOUBLE PRECISION,
    periodo VARCHAR(50)
);


-- 6. Definición de la Tabla: IngresosActividad
-- Almacena información detallada sobre los ingresos generados por productos o actividades económicas del proyecto.
CREATE TABLE IngresosActividad (
    id BIGINT PRIMARY KEY,
    nosolicitud VARCHAR(255) NOT NULL,
    producto VARCHAR(255),
    unidad VARCHAR(50),
    vr_unitario DOUBLE PRECISION,
    no_unidades DOUBLE PRECISION,
    valor DOUBLE PRECISION,
    periodo VARCHAR(50)
);


-- 7. Definición de la Tabla: PlanAmortizacionResumen
-- Resume las condiciones financieras pactadas para una solicitud específica de crédito.
CREATE TABLE PlanAmortizacionResumen (
    id BIGINT PRIMARY KEY,
    nosolicitud VARCHAR(255) NOT NULL,
    total_proyecto DOUBLE PRECISION,
    valor_credito DOUBLE PRECISION,
    aporte_propios DOUBLE PRECISION,
    plazo_meses BIGINT,
    frecuencia_pago VARCHAR(50),
    tipo_credito VARCHAR(50),
    tasa_interes_anual DOUBLE PRECISION,
    tasa_interes_periodica DOUBLE PRECISION
);


-- 8. Conexiones (Claves Foráneas) entre Tablas
-- Estas sentencias establecen las relaciones entre las tablas de detalle
-- y la tabla 'Solicitudes' utilizando el campo 'nosolicitud'.


ALTER TABLE CultivoProyecto
ADD CONSTRAINT fk_cultivoproyecto_solicitud
FOREIGN KEY (nosolicitud) REFERENCES Solicitudes(id);


ALTER TABLE InventarioPecuario
ADD CONSTRAINT fk_inventariopecuario_solicitud
FOREIGN KEY (nosolicitud) REFERENCES Solicitudes(id);


ALTER TABLE CostosDirectos
ADD CONSTRAINT fk_costosdirectos_solicitud
FOREIGN KEY (nosolicitud) REFERENCES Solicitudes(id);


ALTER TABLE PlanAmortizacion
ADD CONSTRAINT fk_planamortizacion_solicitud
FOREIGN KEY (nosolicitud) REFERENCES Solicitudes(id);


ALTER TABLE IngresosActividad
ADD CONSTRAINT fk_ingresosactividad_solicitud
FOREIGN KEY (nosolicitud) REFERENCES Solicitudes(id);


ALTER TABLE PlanAmortizacionResumen
ADD CONSTRAINT fk_planamortizacionresumen_solicitud
FOREIGN KEY (nosolicitud) REFERENCES Solicitudes(id);


SELECT * FROM finagro2;