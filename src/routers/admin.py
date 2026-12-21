from fastapi import APIRouter

from src.depends import AdminDep, AdminServiceDep
from src.schemas.user import UserRoleUpdate, UserRoleUpdateResponse

router = APIRouter(tags=["Admin"], prefix="/admin")


@router.patch("/{user_id}/role", response_model=UserRoleUpdateResponse)
async def update_user_role(
    user_id: int, data: UserRoleUpdate, service: AdminServiceDep, admin: AdminDep
):
    return await service.update_user_role(user_id=user_id, data=data)
