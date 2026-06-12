PRAGMA foreign_keys = OFF;

DROP TABLE IF EXISTS motivos;
DROP TABLE IF EXISTS citas;
DROP TABLE IF EXISTS usuarios;
DROP TABLE IF EXISTS login;

CREATE TABLE motivos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL
);

CREATE TABLE citas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    motivo_id INTEGER NOT NULL,
    fecha TEXT NOT NULL,
    hora TEXT NOT NULL,
    estado TEXT DEFAULT 'pendiente',
    cliente_nombre TEXT NOT NULL,
    cliente_correo TEXT NOT NULL,
    FOREIGN KEY (motivo_id) REFERENCES motivos(id)
);

INSERT INTO motivos (nombre) VALUES ('Consulta');
INSERT INTO motivos (nombre) VALUES ('Asesoría');
INSERT INTO motivos (nombre) VALUES ('Impuestos');
INSERT INTO motivos (nombre) VALUES ('Otros');

CREATE TABLE usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE login (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL,
    fecha_login TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    exito INTEGER NOT NULL,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
);
