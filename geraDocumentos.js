import {readFile, writeFile} from 'node:fs/promises'
function generateDocuments(data) {
    const exercises = new Map();

    // Agrupa os registros por exercício
    for (const item of data) {
        if (!exercises.has(item.id)) {
            exercises.set(item.id, {
                id: item.id,
                name: item.name,
                description: item.description,
                actions: new Map()
            });
        }

        const exercise = exercises.get(item.id);

        const action = normalizeAction(item.role);

        if (!exercise.actions.has(action)) {
            exercise.actions.set(action, []);
        }

        exercise.actions.get(action).push({
            joint: item.joint,
            muscle: item.m_portion,
            muscleGroup: item.m_group,
            movement: item.moviment
        });
    }

    const documents = [];

    for (const exercise of exercises.values()) {
        // Documento geral
        const allRelations = [...exercise.actions.entries()]
            .map(([action, relations]) =>
                formatAction(action, relations)
            );

        documents.push({
            id: `exercise_${exercise.id}_general`,
            exercise_id: exercise.id,
            type: "general",
            content: [
                `Exercício: ${exercise.name}`,
                `Descrição: ${exercise.description}`,
                ...allRelations
            ].join("\n\n"),
            metadata: {
                exercise_id: exercise.id,
                exercise_name: exercise.name,
                document_type: "exercise",
                action: "general"
            }
        });

        // Um documento para cada ação
        for (const [action, relations] of exercise.actions) {
            documents.push({
                id: `exercise_${exercise.id}_${action}`,
                exercise_id: exercise.id,
                type: action,
                content: [
                    `Exercício: ${exercise.name}`,
                    `Ação biomecânica: ${action}`,
                    formatAction(action, relations)
                ].join("\n\n"),
                metadata: {
                    exercise_id: exercise.id,
                    exercise_name: exercise.name,
                    document_type: "exercise",
                    action: action
                }
            });
        }
    }

    return documents;
}

function normalizeAction(role) {
    const value = role.trim().toLowerCase();

    const aliases = {
        "concêncentrico": "concentrica",
        "concêntrico": "concentrica",
        "concêntrica": "concentrica",
        "excênctrica": "excentrica",
        "excêntrica": "excentrica",
        "estabilizador": "estabilizacao"
    };

    return aliases[value] || value;
}

function formatAction(action, relations) {
    // Remove relações duplicadas
    const unique = [
        ...new Map(
            relations.map(item => [
                JSON.stringify(item),
                item
            ])
        ).values()
    ];

    const lines = [
        `Ação: ${action}`,
        "Estruturas envolvidas:"
    ];

    for (const item of unique) {
        lines.push(
            `- Grupo muscular: ${item.muscleGroup}`,
            `  Músculo/porção: ${item.muscle}`,
            `  Articulação: ${item.joint}`,
            `  Movimento: ${item.movement}`
        );
    }

    return lines.join("\n");
}

const main = async () => {
    const dados = JSON.parse(await readFile('dados_brutos.json', 'utf-8'));
    const resultado = generateDocuments(dados)
    const dados_ambbedings = JSON.stringify(resultado);
    await writeFile('dados_embbedings.json', dados_ambbedings)
}
main();
