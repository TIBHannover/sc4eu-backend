from fastapi import HTTPException, status


class OntologyNotFoundException(HTTPException):
    def __init__(self, ontology_id: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ontology {ontology_id} not found",
        )


class OntologyAlreadyExistsException(HTTPException):
    def __init__(self, name: str):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ontology '{name}' already exists in this project, please use another name",
        )


class OntologyQueryMissingException(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either ontology_id or project_id is required",
        )
