def wrong_instruction(direct, pending, qualified):
    return direct and not qualified


def wrong_project_json(compact, markdown, selected):
    return compact


def wrong_unchanged(valid, restricted):
    return restricted or not valid
