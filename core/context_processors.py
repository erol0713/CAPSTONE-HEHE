def staff_status(request):
    """Expose a flag so templates know when the request belongs to a staff account."""
    if not getattr(request.user, "is_authenticated", False):
        return {"is_staff_member": False}

    profile = getattr(request.user, "userprofile", None)
    is_staff_member = (
        request.user.is_staff
        or (profile and getattr(profile, "role", None) == "staff")
    )
    return {"is_staff_member": is_staff_member}
