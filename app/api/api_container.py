from datetime import timedelta

import dso
from dependency_injector import containers, providers
from sqlalchemy.ext.asyncio import async_sessionmaker

import app.api.domains.modules as module_domain
import app.api.domains.modules.services as module_services
import app.api.domains.modules.services.validate_module as validate_module_services
import app.api.domains.objects.repositories as object_repositories
import app.api.domains.objects.services as object_services
import app.api.domains.others.services as others_services
import app.api.domains.users as user_domain
import app.api.domains.werkingsgebieden.repositories as werkingsgebieden_repositories
import app.api.domains.werkingsgebieden.services as werkingsgebied_services
import app.api.events.listeners as event_listeners
from app.api.domains.modules.services.advanced_objects_resolver import AdvancedObjectsResolverFactory
from app.api.domains.modules.services.module_objects_to_models_parser import ModuleObjectsToModelsParser
from app.api.domains.objects.services.gebiedsaanwijzing_service import GebiedsaanwijzingService
from app.api.domains.others.repositories import (
    hoofdlijn_repository,
    object_related_file_repository,
    storage_file_repository,
)
from app.api.domains.publications.publication_container import PublicationContainer
from app.api.events import event_manager
from app.api.services import async_model_validators_service, create_user_service, permission_service
from app.core.db.session import create_async_db_engine
from app.core.services.main_config import MainConfig
from app.core.settings import Settings


class ApiContainer(containers.DeclarativeContainer):
    models_provider = providers.Dependency()
    object_field_mapping_provider = providers.Dependency()
    required_object_fields_rule_mapping = providers.Dependency()
    publication_required_object_fields_rule_mapping = providers.Dependency()

    config = providers.Configuration(pydantic_settings=[Settings()])
    main_config = providers.Singleton(MainConfig, config.MAIN_CONFIG_FILE)

    db_engine = providers.Singleton(
        create_async_db_engine,
        uri=config.SQLALCHEMY_DATABASE_URI,
        echo=config.SQLALCHEMY_ECHO,
    )
    db_session_factory = providers.Singleton(
        async_sessionmaker, bind=db_engine, autoflush=False, expire_on_commit=False
    )

    permission_service = providers.Singleton(
        permission_service.PermissionService,
        main_config=main_config,
    )

    async_model_validators_service = providers.Singleton(async_model_validators_service.AsyncModelValidatorsService)

    pdf_meta_service = providers.Singleton(others_services.PdfMetaService)

    input_geo_werkingsgebieden_repository = providers.Singleton(
        werkingsgebieden_repositories.InputGeoWerkingsgebiedenRepository
    )
    storage_file_repository = providers.Singleton(storage_file_repository.StorageFileRepository)
    object_related_file_repository = providers.Singleton(object_related_file_repository.ObjectRelatedFileRepository)
    object_repository = providers.Singleton(object_repositories.ObjectRepository)
    object_static_repository = providers.Singleton(object_repositories.ObjectStaticRepository)
    asset_repository = providers.Singleton(object_repositories.AssetRepository)
    werkingsgebieden_repository = providers.Singleton(werkingsgebieden_repositories.WerkingsgebiedenRepository)
    sqlite_geometry_repository = providers.Singleton(werkingsgebieden_repositories.SqliteGeometryRepository)
    sqlite_area_geometry_repository = providers.Singleton(werkingsgebieden_repositories.SqliteAreaGeometryRepository)
    postgresql_geometry_repository = providers.Singleton(werkingsgebieden_repositories.PostgresqlGeometryRepository)
    postgresql_area_geometry_repository = providers.Singleton(
        werkingsgebieden_repositories.PostgresqlAreaGeometryRepository
    )
    area_repository = providers.Singleton(werkingsgebieden_repositories.AreaRepository)
    hoofdlijn_repository = providers.Singleton(hoofdlijn_repository.HoofdlijnRepository)

    input_geo_onderverdeling_repository_base = providers.Singleton(
        werkingsgebieden_repositories.InputGeoOnderverdelingRepository
    )
    sqlite_input_geo_onderverdeling_repository = providers.Singleton(
        werkingsgebieden_repositories.SqliteInputGeoOnderverdelingRepository
    )
    postgresql_input_geo_onderverdeling_repository = providers.Singleton(
        werkingsgebieden_repositories.PostgresqlInputGeoOnderverdelingRepository
    )

    module_object_context_repository = providers.Singleton(module_domain.ModuleObjectContextRepository)
    module_object_repository = providers.Singleton(module_domain.ModuleObjectRepository)
    module_repository = providers.Singleton(module_domain.ModuleRepository)
    module_status_repository = providers.Singleton(module_domain.ModuleStatusRepository)
    acknowledged_relations_repository = providers.Singleton(object_repositories.AcknowledgedRelationsRepository)

    geometry_repository = providers.Selector(
        config.DB_TYPE,
        sqlite=sqlite_geometry_repository,
        postgresql=postgresql_geometry_repository,
    )
    area_geometry_repository = providers.Selector(
        config.DB_TYPE,
        sqlite=sqlite_area_geometry_repository,
        postgresql=postgresql_area_geometry_repository,
    )
    input_geo_onderverdeling_repository = providers.Selector(
        config.DB_TYPE,
        sqlite=sqlite_input_geo_onderverdeling_repository,
        postgresql=postgresql_input_geo_onderverdeling_repository,
    )

    gebiedsaanwijzing_service = providers.Singleton(GebiedsaanwijzingService)

    dso_gebiedsaanwijzingen_factory = providers.Factory(
        dso.GebiedsaanwijzingenFactory,
    )
    dso_thema_factory = providers.Factory(
        dso.ThemaFactory,
    )

    publication = providers.Container(
        PublicationContainer,
        config=config,
        main_config=main_config,
        dso_gebiedsaanwijzingen_factory=dso_gebiedsaanwijzingen_factory,
        object_field_mapping_provider=object_field_mapping_provider,
        publication_required_object_fields_rule_mapping=publication_required_object_fields_rule_mapping,
        area_geometry_repository=area_geometry_repository,
        area_repository=area_repository,
        asset_repository=asset_repository,
        hoofdlijn_repository=hoofdlijn_repository,
        storage_file_repository=storage_file_repository,
        dso_thema_factory=dso_thema_factory,
        async_model_validators_service=async_model_validators_service,
    )

    html_images_extractor_factory = providers.Factory(
        event_listeners.HtmlImagesExtractorFactory,
        asset_repository=asset_repository,
    )
    image_inserter_factory = providers.Factory(
        event_listeners.ImageInserterFactory,
        asset_repository=asset_repository,
    )
    html_images_inserter_factory = providers.Factory(
        event_listeners.HtmlImagesInserterFactory,
        asset_repository=asset_repository,
    )
    store_images_extractor_factory = providers.Factory(
        event_listeners.StoreImagesExtractorFactory,
        asset_repository=asset_repository,
    )

    access_token_lifetime = providers.Callable(timedelta, minutes=config.ACCESS_TOKEN_EXPIRE_MINUTES)

    security = providers.Factory(
        user_domain.Security,
        secret_key=config.SECRET_KEY,
        token_lifetime=access_token_lifetime,
    )
    user_repository = providers.Factory(user_domain.UserRepository, security=security)
    create_user_service = providers.Singleton(
        create_user_service.CreateUserService, repository=user_repository, security=security
    )

    advanced_objects_resolver_factory = providers.Singleton(AdvancedObjectsResolverFactory)

    add_relations_service_factory = providers.Singleton(object_services.AddRelationsServiceFactory)
    join_werkingsgebieden_service_factory = providers.Singleton(
        werkingsgebied_services.JoinWerkingsgebiedenServiceFactory
    )
    join_objects_service_factory = providers.Singleton(
        object_services.JoinObjectsServiceFactory,
        object_repository=object_repository,
    )
    join_gebiedengroepen_service_factory = providers.Singleton(
        werkingsgebied_services.JoinGebiedenGroepenServiceFactory,
        object_repository=object_repository,
    )
    join_gebiedsaanwijzingen_service_factory = providers.Singleton(
        werkingsgebied_services.JoinGebiedsaanwijzingenServiceFactory,
        gebiedsaanwijzing_service,
        advanced_objects_resolver_factory,
    )
    join_hoofdlijnen_service_factory = providers.Singleton(
        others_services.JoinHoofdlijnenServiceFactory,
    )
    column_image_inserter_factory = providers.Singleton(
        object_services.ColumnImageInserterFactory,
        asset_repository=asset_repository,
    )
    add_public_revisions_service_factory = providers.Singleton(module_services.AddPublicRevisionsServiceFactory)
    add_next_object_versions_service_factory = providers.Singleton(object_services.AddNextObjectVersionServiceFactory)
    add_werkingsgebied_related_objects_service_factory = providers.Singleton(
        object_services.AddWerkingsgebiedRelatedObjectsServiceFactory
    )
    join_documents_service_factory = providers.Singleton(object_services.JoinDocumentsServiceFactory)
    join_related_files_service_factory = providers.Singleton(object_services.JoinRelatedFilesServiceFactory)
    resolve_child_objects_via_hierarchy_service_factory = providers.Singleton(
        object_services.ResolveChildObjectsViaHierarchyServiceFactory
    )
    area_processor_service_factory = providers.Singleton(
        werkingsgebied_services.AreaProcessorServiceFactory,
        onderverdeling_repository=input_geo_onderverdeling_repository,
        area_repository=area_repository,
        area_geometry_repository=area_geometry_repository,
    )

    manage_object_context_service = providers.Factory(
        module_services.ManageObjectContextService,
        module_object_context_repository=module_object_context_repository,
    )

    module_objects_to_models_parser = providers.Singleton(
        ModuleObjectsToModelsParser,
        models_provider=models_provider,
    )

    validate_module_service = providers.Singleton(
        validate_module_services.ValidateModuleService,
        rules=providers.List(
            providers.Singleton(
                validate_module_services.RequiredObjectFieldsRule,
                object_map=required_object_fields_rule_mapping,
                async_model_validators_service=async_model_validators_service,
            ),
            providers.Singleton(
                validate_module_services.RequireExistingHierarchyCodeRule,
                main_config=main_config,
                repository=publication.object_repository,
            ),
            providers.Singleton(
                validate_module_services.NewestInputGeoOnderverdelingUsedRule,
                main_config=main_config,
                area_repository=area_repository,
                geo_repository=input_geo_onderverdeling_repository,
            ),
            providers.Singleton(
                validate_module_services.ForbidEmptyHtmlNodesRule,
                main_config=main_config,
            ),
            providers.Singleton(
                validate_module_services.ForbiddenHtmlTagsRule,
                main_config=main_config,
            ),
            providers.Singleton(
                validate_module_services.AreaDesignationRefCheckRule,
                main_config=main_config,
                dso_gebiedsaanwijzingen_factory=dso_gebiedsaanwijzingen_factory,
            ),
            providers.Singleton(
                validate_module_services.ThemasCheckRule,
                main_config=main_config,
                dso_thema_factory=dso_thema_factory,
            ),
            providers.Singleton(
                validate_module_services.HoofdlijnenCheckRule,
                main_config=main_config,
                hoofdlijn_repository=hoofdlijn_repository,
            ),
            providers.Singleton(validate_module_services.CheckEmptyAreaDesignationTextRule, main_config=main_config),
        ),
    )

    validate_module_runner = providers.Singleton(
        validate_module_services.ValidateModuleRunner,
        module_object_repository=module_object_repository,
        validate_module_service=validate_module_service,
    )

    object_provider = providers.Factory(
        module_services.ObjectProvider,
        object_repository=object_repository,
        module_object_repository=module_object_repository,
    )

    patch_gebiedengroep_input_geo_service_factory = providers.Singleton(
        werkingsgebied_services.PatchGebiedengroepInputGeoServiceFactory,
        object_static_repository=object_static_repository,
        module_object_repository=module_object_repository,
        object_context_service=manage_object_context_service,
        area_repository=area_repository,
        area_geometry_repository=area_geometry_repository,
    )

    event_listeners = providers.Factory(
        event_manager.ApiEventListeners,
        listeners=providers.List(
            # RetrievedObjectsEvent
            providers.Factory(
                event_listeners.AddRelationsToObjectsListener,
                relations_factory=add_relations_service_factory,
            ),
            providers.Factory(
                event_listeners.JoinWerkingsgebiedenToObjectsListener,
                service_factory=join_werkingsgebieden_service_factory,
            ),
            providers.Factory(
                event_listeners.JoinGebiedenGroepForObjectListener,
                service_factory=join_gebiedengroepen_service_factory,
            ),
            providers.Factory(
                event_listeners.JoinGebiedsaanwijzingenForObjectListener,
                service_factory=join_gebiedsaanwijzingen_service_factory,
                models_provider=models_provider,
            ),
            providers.Factory(
                event_listeners.JoinObjectsForObjectListener,
                service_factory=join_objects_service_factory,
            ),
            providers.Factory(
                event_listeners.InsertHtmlImagesForObjectListener,
                service_factory=html_images_inserter_factory,
            ),
            providers.Factory(
                event_listeners.GetColumnImagesForObjectListener,
                service_factory=column_image_inserter_factory,
            ),
            providers.Factory(
                event_listeners.GetImagesForObjectListener,
                service_factory=image_inserter_factory,
            ),
            providers.Factory(
                event_listeners.AddPublicRevisionsToObjectsListener,
                service_factory=add_public_revisions_service_factory,
            ),
            providers.Factory(
                event_listeners.AddNextObjectVersionToObjectsListener,
                service_factory=add_next_object_versions_service_factory,
            ),
            providers.Factory(
                event_listeners.AddWerkingsgebiedRelatedObjectsToObjectsListener,
                service_factory=add_werkingsgebied_related_objects_service_factory,
            ),
            providers.Factory(
                event_listeners.JoinDocumentsToObjectsListener,
                service_factory=join_documents_service_factory,
            ),
            providers.Factory(
                event_listeners.ObjectResolveChildObjectsViaHierarchyListener,
                service_factory=resolve_child_objects_via_hierarchy_service_factory,
            ),
            providers.Factory(
                event_listeners.JoinRelatedFilesToObjectsListener,
                service_factory=join_related_files_service_factory,
            ),
            providers.Factory(
                event_listeners.JoinHoofdlijnenForObjectListener,
                service_factory=join_hoofdlijnen_service_factory,
            ),
            # RetrievedModuleObjectsEvent
            providers.Factory(
                event_listeners.InsertHtmlImagesForModuleListener,
                service_factory=html_images_inserter_factory,
            ),
            providers.Factory(
                event_listeners.GetColumnImagesForModuleObjectListener,
                service_factory=column_image_inserter_factory,
            ),
            providers.Factory(
                event_listeners.JoinWerkingsgebiedToModuleObjectsListener,
                service_factory=join_werkingsgebieden_service_factory,
            ),
            providers.Factory(
                event_listeners.JoinObjectsForModuleObjectListener,
                service_factory=join_objects_service_factory,
            ),
            providers.Factory(
                event_listeners.JoinGebiedenGroepForModuleObjectListener,
                service_factory=join_gebiedengroepen_service_factory,
            ),
            providers.Factory(
                event_listeners.JoinGebiedsaanwijzingenForModuleObjectListener,
                service_factory=join_gebiedsaanwijzingen_service_factory,
                models_provider=models_provider,
            ),
            providers.Factory(
                event_listeners.GetImagesForModuleListener,
                service_factory=image_inserter_factory,
            ),
            providers.Factory(
                event_listeners.AddRelationsToModuleObjectsListener,
                service_factory=add_relations_service_factory,
            ),
            providers.Factory(
                event_listeners.JoinDocumentsToModuleObjectsListener,
                service_factory=join_documents_service_factory,
            ),
            providers.Factory(
                event_listeners.ResolveChildObjectsViaHierarchyToModuleObjectListener,
                service_factory=resolve_child_objects_via_hierarchy_service_factory,
            ),
            providers.Factory(
                event_listeners.JoinHoofdlijnenForModuleObjectListener,
                service_factory=join_hoofdlijnen_service_factory,
            ),
            # BeforeSelectExecutionEvent
            providers.Factory(event_listeners.OptimizeSelectQueryListener),
            # ModuleObjectPatchedEvent
            providers.Factory(
                event_listeners.StoreImagesListener,
                service_factory=store_images_extractor_factory,
            ),
            providers.Factory(
                event_listeners.ExtractHtmlImagesListener,
                extractor_factory=html_images_extractor_factory,
            ),
            providers.Factory(
                event_listeners.ChangeAreaListener,
                service_factory=area_processor_service_factory,
            ),
        ),
    )
    event_manager = providers.Singleton(
        event_manager.ApiEventManager,
        event_listeners=event_listeners,
    )
