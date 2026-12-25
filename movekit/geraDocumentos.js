import fs from 'fs'
import path from 'path'
import {
    MUSCLE_MAP,
    MOVEMENT_MAP,
    EQUIPMENT_MAP,
    DIFFICULTY_MAP,
    FORCE_TYPE_MAP,
    MECHANIC_MAP,
    MUSCLE_SYNONYMS,
    NAME_PT_MAP,
} from "./traducao_termos.js";

function translateMuscle(muscle) {
    const pt = MUSCLE_MAP[muscle] || muscle;
    const syn = MUSCLE_SYNONYMS[pt];
    return syn ? `${pt} (${syn})` : pt;
}

function translateList(list, mapper) {
    if (!list || list.length === 0) return "";
    return list.map((item) => mapper[item] || item).join(", ");
}

function getExerciseNamePt(ex) {
    // Tenta tradução manual pelo nome em inglês
    if (NAME_PT_MAP[ex.name]) return NAME_PT_MAP[ex.name];

    // Tenta por aliases (alguns exercícios têm alias que bate com o mapa)
    if (ex.aliases) {
        for (const alias of ex.aliases) {
            if (NAME_PT_MAP[alias]) return NAME_PT_MAP[alias];
        }
    }

    // Fallback: mantém o nome em inglês
    return null;
}

/**
    * Gera o texto do documento para embedding a partir de um exercício do MoveKit.
    * @param {Object} ex - Objeto do exercício do JSON do MoveKit
    * @returns {string} Texto do documento
    */
    function exerciseToDocument(ex) {
        const namePt = getExerciseNamePt(ex);
        const parts = [];

        // Nome principal
        if (namePt) {
            parts.push(`Exercício: ${namePt}`);
            if (namePt !== ex.name) {
                parts.push(`Nome em inglês: ${ex.name}`);
            }
        } else {
            parts.push(`Exercício: ${ex.name}`);
        }

        // Aliases (sinônimos em inglês)
        if (ex.aliases && ex.aliases.length > 0) {
            parts.push(`Também conhecido como: ${ex.aliases.join(", ")}`);
        }

        // Músculos
        if (ex.primaryMuscles && ex.primaryMuscles.length > 0) {
            const muscles = ex.primaryMuscles.map(translateMuscle).join(", ");
            parts.push(`Músculos principais: ${muscles}`);
        }

        if (ex.secondaryMuscles && ex.secondaryMuscles.length > 0) {
            const muscles = ex.secondaryMuscles.map(translateMuscle).join(", ");
            parts.push(`Músculos secundários: ${muscles}`);
        }

        // Equipamento
        if (ex.equipment && ex.equipment.length > 0) {
            parts.push(`Equipamento: ${translateList(ex.equipment, EQUIPMENT_MAP)}`);
        }

        // Padrão de movimento
        if (ex.movementPattern && ex.movementPattern.length > 0) {
            parts.push(`Padrão de movimento: ${translateList(ex.movementPattern, MOVEMENT_MAP)}`);
        }

        // Mecânica
        if (ex.mechanic) {
            parts.push(`Mecânica: ${MECHANIC_MAP[ex.mechanic] || ex.mechanic}`);
        }

        // Tipo de força
        if (ex.forceType) {
            parts.push(`Tipo de força: ${FORCE_TYPE_MAP[ex.forceType] || ex.forceType}`);
        }

        // Dificuldade
        if (ex.difficulty) {
            parts.push(`Dificuldade: ${DIFFICULTY_MAP[ex.difficulty] || ex.difficulty}`);
        }

        // Unilateral
        parts.push(`Unilateral: ${ex.isUnilateral ? "Sim" : "Não"}`);

        return parts.join("\n");
    }

/**
    * Gera metadados para filtragem no ChromaDB.
    */
    function exerciseToMetadata(ex) {
        const namePt = getExerciseNamePt(ex);
        return {
            // exercise_id: String(ex.id),
            exercise_name: ex.name,
            exercise_name_pt: namePt || ex.name,
            primary_muscle: ex.primaryMuscles?.[0] || "",
            movement_pattern: ex.movementPattern?.[0] || "",
            difficulty: ex.difficulty || "",
            equipment: (ex.equipment || []).join(", "),
            is_unilateral: Boolean(ex.isUnilateral),
        };
    }
// build-documents.js
const INPUT_FILE = "movekit/exercises.json";
const OUTPUT_FILE = "movekit/movekit.documents.json";

function main() {
    const raw = fs.readFileSync(INPUT_FILE, "utf-8");
    const data = JSON.parse(raw);

    const exercises = data.exercises || data;
    console.log(`Total de exercícios: ${exercises.length}`);

    const documents = exercises.map((ex) => ({
        id: `exercise_${ex.id}`,
        content: exerciseToDocument(ex),
        metadata: exerciseToMetadata(ex),
    }));

    fs.writeFileSync(OUTPUT_FILE, JSON.stringify(documents, null, 2), "utf-8");
    console.log(`Documentos salvos em ${OUTPUT_FILE}`);

    // Mostra um exemplo
    console.log("\n--- Exemplo de documento ---");
    console.log(documents[0].document);
    console.log("\n--- Metadados ---");
    console.log(documents[0].metadata);
}

main();

