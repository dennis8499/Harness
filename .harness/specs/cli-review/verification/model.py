def instruction(direct: bool, pending: bool, qualified: bool) -> bool:
    """post: __return__ == (not (pending or not direct))"""
    return direct and not pending


def old_instruction(direct: bool, pending: bool, qualified: bool) -> bool:
    return direct and not qualified


def project_json(compact: bool, markdown: bool, selected: bool) -> bool:
    """post: __return__ == (not (not compact or markdown or selected))"""
    return compact and not markdown and not selected


def old_project_json(compact: bool, markdown: bool, selected: bool) -> bool:
    return compact


def unchanged(valid: bool, restricted: bool) -> bool:
    """post: __return__ == (not (not valid or restricted))"""
    return valid and not restricted


def old_unchanged(valid: bool, restricted: bool) -> bool:
    return not restricted and valid
