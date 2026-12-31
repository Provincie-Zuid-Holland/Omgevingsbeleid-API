from enum import Enum


class Permissions(str, Enum):
    # User
    user_can_create_user = "user_can_create_user"
    user_can_edit_user = "user_can_edit_user"
    user_can_reset_user_password = "user_can_reset_user_password"

    # Object

    # Object Static
    can_patch_object_static = "can_patch_object_static"

    # Relations
    relations_can_overwrite_relations = "relations_can_overwrite_relations"

    # Acknowledged Relations
    acknowledged_relations_can_request_relation = "acknowledged_relations_can_request_relation"
    acknowledged_relations_can_edit_relation = "acknowledged_relations_can_edit_relation"

    # Atemporal Object
    atemporal_can_create_object = "atemporal_can_create_object"
    atemporal_can_edit_object = "atemporal_can_edit_object"
    atemporal_can_delete_object = "atemporal_can_delete_object"

    # Module
    module_can_create_module = "module_can_create_module"
    module_can_close_module = "module_can_close_module"
    module_can_edit_module = "module_can_edit_module"
    module_can_activate_module = "module_can_activate_module"
    module_can_complete_module = "module_can_complete_module"
    module_can_patch_module_status = "module_can_patch_module_status"
    module_can_add_new_object_to_module = "module_can_add_new_object_to_module"
    module_can_add_existing_object_to_module = "module_can_add_existing_object_to_module"
    module_can_edit_module_object_context = "module_can_edit_module_object_context"
    module_can_remove_object_from_module = "module_can_remove_object_from_module"
    module_can_patch_object_in_module = "module_can_patch_object_in_module"

    # Publication
    publication_can_create_publication_template = "publication_can_create_publication_template"
    publication_can_edit_publication_template = "publication_can_edit_publication_template"
    publication_can_view_publication_template = "publication_can_view_publication_template"

    publication_can_create_publication_environment = "publication_can_create_publication_environment"
    publication_can_edit_publication_environment = "publication_can_edit_publication_environment"
    publication_can_view_publication_environment = "publication_can_view_publication_environment"

    publication_can_create_publication_aoj = "publication_can_create_publication_aoj"
    publication_can_view_publication_aoj = "publication_can_view_publication_aoj"

    publication_can_create_publication_act = "publication_can_create_publication_act"
    publication_can_edit_publication_act = "publication_can_edit_publication_act"
    publication_can_close_publication_act = "publication_can_close_publication_act"
    publication_can_view_publication_act = "publication_can_view_publication_act"

    publication_can_create_publication = "publication_can_create_publication"
    publication_can_edit_publication = "publication_can_edit_publication"
    publication_can_view_publication = "publication_can_view_publication"

    publication_can_create_publication_version = "publication_can_create_publication_version"
    publication_can_edit_publication_version = "publication_can_edit_publication_version"
    publication_can_view_publication_version = "publication_can_view_publication_version"
    publication_can_delete_publication_version_attachment = "publication_can_delete_publication_version_attachment"
    publication_can_upload_publication_version_attachment = "publication_can_upload_publication_version_attachment"
    publication_can_download_publication_version_attachment = "publication_can_download_publication_version_attachment"

    publication_can_create_publication_act_package = "publication_can_create_publication_act_package"
    publication_can_view_publication_act_package = "publication_can_view_publication_act_package"
    publication_can_download_publication_act_package = "publication_can_download_publication_act_package"
    publication_can_abort_publication_act_package = "publication_can_abort_publication_act_package"

    publication_can_upload_publication_act_package_report = "publication_can_upload_publication_act_package_report"
    publication_can_view_publication_act_package_report = "publication_can_view_publication_act_package_report"
    publication_can_download_publication_act_package_report = "publication_can_download_publication_act_package_report"

    publication_can_create_publication_announcement = "publication_can_create_publication_announcement"
    publication_can_edit_publication_announcement = "publication_can_edit_publication_announcement"
    publication_can_view_publication_announcement = "publication_can_view_publication_announcement"

    publication_can_create_publication_announcement_package = "publication_can_create_publication_announcement_package"
    publication_can_view_publication_announcement_package = "publication_can_view_publication_announcement_package"
    publication_can_download_publication_announcement_package = (
        "publication_can_download_publication_announcement_package"
    )

    publication_can_upload_publication_announcement_package_report = (
        "publication_can_upload_publication_announcement_package_report"
    )
    publication_can_view_publication_announcement_package_report = (
        "publication_can_view_publication_announcement_package_report"
    )
    publication_can_download_publication_announcement_package_report = (
        "publication_can_download_publication_announcement_package_report"
    )
    publication_can_view_unified_packages = "publication_can_view_unified_packages"

    # Storage files
    storage_file_can_upload_files = "storage_file_can_upload_files"

    # Object Related Files
    object_related_files_can_create_object_related_file = "object_related_files_can_create_object_related_file"
    object_related_files_can_delete_object_related_file = "object_related_files_can_delete_object_related_file"

    # Hoofdlijnen
    hoofdlijnen_can_create_hoofdlijn = "hoofdlijnen_can_create_hoofdlijn"
    hoofdlijnen_can_edit_hoofdlijn = "hoofdlijnen_can_edit_hoofdlijn"
    hoofdlijnen_can_delete_hoofdlijn = "hoofdlijnen_can_delete_hoofdlijn"
