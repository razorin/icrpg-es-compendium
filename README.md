# ICRPG (Español) — Compendios

Módulo privado de **Foundry VTT (v13+)** con compendios en español extraídos del manual *Index Card RPG: Master Edition* para el sistema [ICRPG (`icrpgme`)](https://github.com/ClipplerBlood/icrpgme). Pensado para usarse junto con el módulo de traducción de interfaz [`icrpg-es`](https://github.com/razorin/icrpg-es).

> **Aviso:** Este repositorio es **privado** porque incluye textos e ilustraciones con derechos de autor del manual original.

## Contenido incluido

Todos los compendios aparecen agrupados en la carpeta de compendios **ICRPG — Español**:

1. **Monstruos** (`Actor`, 48 entradas — págs. 120–143 del manual)
   - Características, esfuerzos, modificador global de tiradas, corazones, acciones extra y acciones clicables ajustadas al modelo de datos de `icrpgme`.
   - Retrato y token configurados con la ilustración recortada y con fondo transparente (`assets/monsters/*.webp`).
   - *Notas de adaptación al sistema:*
     - **Agnar** (`+5 FUE, +3 TODO LO DEMÁS`) y **Azote sombrío** (`+5 DES, +2 TODAS LAS TIRADAS`) guardan el bono global en *Todas las tiradas* y el diferencial (+2 FUE / +3 DES) en el atributo, ya que `icrpgme` suma `atributo + características.todo + todas las tiradas`.
     - **Portal voraz** tiene 11 corazones en el manual; como `icrpgme` limita el máximo a 10 corazones (100 PG), se configura con 10 corazones y la nota `+1 ♥ (11 corazones en total)` en salud adicional.
2. **Conjuros** (`Item` de tipo `spell`, 95 entradas — págs. 338–369 del manual)
   - Doble clasificación en carpetas anidadas **Tipo > Nivel**:
     - **Arcanos** (32): Nivel I (14), Nivel II (9), Nivel III (3), Nivel IV (6)
     - **Sagrados** (30): Nivel I (14), Nivel II (7), Nivel III (6), Nivel IV (3)
     - **Infernales** (33): Nivel I (10), Nivel II (11), Nivel III (7), Nivel IV (5)
   - Campos rellenados en el propio ítem `spell`: `spellType`, `spellLevel`, `target`, `duration`, `flavorText` y `description` (texto plano compatible con ficha v1/v2 y tarjetas de chat de `icrpgme`).
3. **Tablas** (`RollTable`, 29 tablas, 1.300 resultados — págs. 372–399 del manual)
   - Formato nativo Foundry v13+ (`TableResult` con `description` y `documentUuid`) con fórmula de dado configurada (`1d20` o `1d100`).
   - Organizadas en carpetas:
     - **Localizaciones** (2 × `1d20`)
     - **Obstáculos** (2 × `1d20`)
     - **Objetivos** (2 × `1d20`)
     - **Héroes** > *Orígenes de los héroes* (2 × `1d20`) y *Lo esencial del héroe* (8 × `1d20`)
     - **Monstruos** > *Seleccionador de monstruos* (1 × `1d100`, con enlaces `@UUID` clicables a los 48 actores del bestiario y a *Mejora del monstruo*) y *Creador de monstruos* (4 × `1d20`)
     - **Botín** (8 × `1d100`: Antiguo, Miserable, Maldito, Ciencia ficción, Épico, Extraño, Montaña Fantasma y Mágico, con enlaces `@UUID` entre tablas cruzadas)

## Instalación

Al ser un **repositorio privado**, Foundry no puede descargar el manifiesto directamente sin autenticación. Usa uno de estos dos métodos:

### Opción A: Descargar el `.zip` de Releases (recomendado)
1. Inicia sesión en GitHub y descarga `icrpg-es-compendium.zip` desde [Releases](https://github.com/razorin/icrpg-es-compendium/releases/latest).
2. Descomprímelo dentro de tu carpeta de módulos de Foundry:
   - Windows: `%LOCALAPPDATA%\FoundryVTT\Data\modules\icrpg-es-compendium\`
   - Linux/servidor: `<foundry-data>/Data/modules/icrpg-es-compendium/`
   - Comprueba que `module.json` queda directamente en `icrpg-es-compendium/module.json`.
3. Reinicia Foundry y activa **ICRPG (Español) — Compendios** en *Configuración > Gestionar módulos* dentro de un mundo de `icrpgme`.

### Opción B: Clonar directamente en el servidor de Foundry
```bash
cd <foundry-data>/Data/modules
git clone git@github.com:razorin/icrpg-es-compendium.git
```
El repositorio ya incluye los packs LevelDB compilados en `packs/` y las imágenes en `assets/`, por lo que queda listo tras reiniciar Foundry.

## Desarrollo y recompilación

Requisitos: Node.js ≥ 20 y Python 3.10+.

```bash
npm install          # instala @foundryvtt/foundryvtt-cli
npm run pack         # compila packs-src/* -> packs/* (LevelDB)
npm run validate     # valida module.json, esquemas, imágenes, rangos y @UUID
npm run unpack       # extrae packs/* -> packs-src/*
```

### Publicar una nueva versión
Crea un release en GitHub con un tag `vX.Y.Z` (por ejemplo `v1.0.1`). El flujo de GitHub Actions recompila los packs, ejecuta `scripts/validate.py`, actualiza `version` en `module.json` y adjunta `icrpg-es-compendium.zip` al release.
