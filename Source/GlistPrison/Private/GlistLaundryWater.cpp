#include "GlistLaundryWater.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "UObject/ConstructorHelpers.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
float Smooth(float A,float B,float X){const float T=FMath::Clamp((X-A)/(B-A),0.f,1.f);return T*T*(3-2*T);}
float GroundNoise(float X,float Y)
{
    auto Hash=[](int32 X0,int32 Y0)
    {
        uint32 H=uint32(X0)*0x8da6b343u^uint32(Y0)*0xd8163841u;H^=H>>13;H*=0x85ebca6bu;H^=H>>16;
        return float(H&65535u)/65535.f;
    };
    const int32 IX=FMath::FloorToInt(X),IY=FMath::FloorToInt(Y);
    const float U=Smooth(0,1,X-IX),V=Smooth(0,1,Y-IY);
    return FMath::Lerp(FMath::Lerp(Hash(IX,IY),Hash(IX+1,IY),U),FMath::Lerp(Hash(IX,IY+1),Hash(IX+1,IY+1),U),V)*2-1;
}
float Shore(const FVector& P,const FVector2D& Extent,float Variation,int32 Seed)
{
    const FVector2D Q(P.X/Extent.X,P.Y/Extent.Y);
    const float Size=FMath::Min(Extent.X,Extent.Y);
    float Distance=(1-Q.Size())*Size;
    const int32 Variant=Seed%3;
    if(Variant!=0)
    {
        const FVector2D Lobe((Q.X-(Variant==1?.52:-.46))*1.7,(Q.Y-(Variant==1?-.22:.27))*1.5);
        const float Other=(1-Lobe.Size())*Size/1.7f,K=Size*.12f;
        const float H=FMath::Max(K-FMath::Abs(Distance-Other),0.f)/K;
        Distance=FMath::Max(Distance,Other)+H*H*K*.25f;
    }
    Distance+=Variation*Size*(.72f*GroundNoise(Q.X*3.1f+Seed*1.17f,Q.Y*3.1f+Seed*.73f)+.28f*GroundNoise(Q.X*8.6f+Seed*.31f,Q.Y*8.6f+Seed*2.13f));
    return Smooth(-1.5f,2.5f,Distance);
}
}

AGlistLaundryWater::AGlistLaundryWater()
{
    PrimaryActorTick.bCanEverTick=true;
    RootComponent=CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
    Puddle=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ShallowPuddleSurface"));Puddle->SetupAttachment(RootComponent);
    Puddle->SetCollisionEnabled(ECollisionEnabled::NoCollision);Puddle->SetGenerateOverlapEvents(false);
    Puddle->SetCastShadow(false);Puddle->SetCanEverAffectNavigation(false);Puddle->bReceivesDecals=false;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Pool(TEXT("/Game/Prison/Materials/Puddles/M_EditableShallowPuddle"));
    if(Plane.Succeeded())Puddle->SetStaticMesh(Plane.Object);
    if(Pool.Succeeded())Puddle->SetMaterial(0,Pool.Object);
    Droplets=CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("SmallSplashes"));Droplets->SetupAttachment(RootComponent);
    Droplets->SetCollisionEnabled(ECollisionEnabled::NoCollision);Droplets->SetGenerateOverlapEvents(false);
    Droplets->SetCastShadow(false);Droplets->SetCanEverAffectNavigation(false);
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> DropMaterial(TEXT("/Game/Prison/Materials/LaundryWater/M_Laundry_Droplet"));
    if(Sphere.Succeeded())Droplets->SetStaticMesh(Sphere.Object);
    if(DropMaterial.Succeeded())Droplets->SetMaterial(0,DropMaterial.Object);
}

void AGlistLaundryWater::OnConstruction(const FTransform& Transform)
{
    Super::OnConstruction(Transform);
    HalfExtent.X=FMath::Max(10.,HalfExtent.X);HalfExtent.Y=FMath::Max(10.,HalfExtent.Y);
    ShapeSeed=FMath::Clamp(ShapeSeed,0,9999);EdgeVariation=FMath::Clamp(EdgeVariation,0.f,.35f);
    // The transparent border has room for irregular lobes; actor scale is applied by the component hierarchy.
    Puddle->SetRelativeLocation(FVector(0,0,.45f));
    Puddle->SetRelativeScale3D(FVector(HalfExtent.X*1.5f/50.f,HalfExtent.Y*1.5f/50.f,1));
    auto* PoolBase=GetClass()->GetDefaultObject<AGlistLaundryWater>()->Puddle->GetMaterial(0);
    if(!PuddleSurface||PuddleSurface->GetOuter()!=this)PuddleSurface=PoolBase?UMaterialInstanceDynamic::Create(PoolBase,this):nullptr;
    Puddle->SetMaterial(0,PuddleSurface);
    if(PuddleSurface)
    {
        const auto P=GetActorLocation(),Scale=GetActorScale3D();
        auto Safe=[](double V){return FMath::Abs(V)<.001?(V<0?-.001:.001):V;};
        const FVector X=GetActorQuat().GetAxisX()/(HalfExtent.X*Safe(Scale.X)),Y=GetActorQuat().GetAxisY()/(HalfExtent.Y*Safe(Scale.Y));
        PuddleSurface->SetVectorParameterValue(TEXT("Center"),FLinearColor(P.X,P.Y,P.Z,0));
        PuddleSurface->SetVectorParameterValue(TEXT("Extent"),FLinearColor(HalfExtent.X,HalfExtent.Y,0,0));
        PuddleSurface->SetVectorParameterValue(TEXT("BasisX"),FLinearColor(X.X,X.Y,X.Z,0));
        PuddleSurface->SetVectorParameterValue(TEXT("BasisY"),FLinearColor(Y.X,Y.Y,Y.Z,0));
        PuddleSurface->SetScalarParameterValue(TEXT("Seed"),ShapeSeed);
        PuddleSurface->SetScalarParameterValue(TEXT("Variation"),EdgeVariation);
        PuddleSurface->SetScalarParameterValue(TEXT("Roughness"),FMath::Clamp(SurfaceRoughness,.04f,.35f));
        PuddleSurface->SetScalarParameterValue(TEXT("Depth"),FMath::Clamp(OpticalDepth,.05f,2.f));
    }
}
#if WITH_EDITOR
void AGlistLaundryWater::PostEditMove(bool bFinished){Super::PostEditMove(bFinished);OnConstruction(GetActorTransform());}
void AGlistLaundryWater::PostEditChangeProperty(FPropertyChangedEvent& Event){Super::PostEditChangeProperty(Event);if(!IsTemplate())OnConstruction(GetActorTransform());}
#endif
void AGlistLaundryWater::BeginPlay()
{
    Super::BeginPlay();
    if(GetNetMode()==NM_DedicatedServer){SetActorTickEnabled(false);return;}
    if(!PuddleSurface)OnConstruction(GetActorTransform());
    SetActorTickEnabled(false);
}
void AGlistLaundryWater::PostRegisterAllComponents()
{
    Super::PostRegisterAllComponents();
    if(!IsTemplate()&&Puddle)OnConstruction(GetActorTransform());
}
float AGlistLaundryWater::WetnessAt(const FVector& P) const
{
    const auto Scale=GetActorScale3D();if(FMath::Abs(Scale.X)<.001f||FMath::Abs(Scale.Y)<.001f||FMath::Abs(Scale.Z)<.001f)return 0;
    const FVector Local=GetActorTransform().InverseTransformPosition(P);
    if(FMath::Abs(Local.Z*Scale.Z)>.8f)return 0;
    return Shore(Local,HalfExtent,EdgeVariation,ShapeSeed);
}
bool AGlistLaundryWater::AddFootstep(const FVector& P,bool bRunning)
{
    if(!PuddleSurface||WetnessAt(P)<.65f||GetNetMode()==NM_DedicatedServer)return false;
    const float Now=GetWorld()->GetTimeSeconds();
    for(auto* Material:{PuddleSurface.Get()})if(Material)
        Material->SetVectorParameterValue(FName(*FString::Printf(TEXT("Step%d"),NextRipple)),FLinearColor(P.X,P.Y,Now,bRunning?1.f:.45f));
    NextRipple=(NextRipple+1)%8;
    if(bRunning)
    {
        if(Drops.IsEmpty())
        {
            Drops.SetNum(48);
            for(int32 I=0;I<Drops.Num();++I)Droplets->AddInstance(FTransform(FQuat::Identity,FVector::ZeroVector,FVector::ZeroVector));
        }
        for(int32 I=0;I<6;++I)
        {
            auto& Drop=Drops[NextDrop];NextDrop=(NextDrop+1)%Drops.Num();
            const float Angle=I*UE_TWO_PI/6+FMath::FRandRange(-.2f,.2f);
            Drop.Origin=P+FVector(0,0,.8f);Drop.Born=Now;
            Drop.Velocity=FVector(FMath::Cos(Angle)*FMath::FRandRange(22.f,48.f),FMath::Sin(Angle)*FMath::FRandRange(22.f,48.f),FMath::FRandRange(48.f,85.f));
        }
        SetActorTickEnabled(true);
    }
    if(FParse::Param(FCommandLine::Get(),TEXT("GlistLaundryWaterTest")))
        UE_LOG(LogTemp,Display,TEXT("GLIST_WATER_STEP running=%d drops=%d x=%.1f y=%.1f"),bRunning,bRunning?6:0,P.X,P.Y);
    return true;
}
void AGlistLaundryWater::Tick(float Dt)
{
    Super::Tick(Dt);bool Active=false;
    const float Now=GetWorld()->GetTimeSeconds();
    for(int32 I=0;I<Drops.Num();++I)
    {
        const auto& Drop=Drops[I];const float Age=Now-Drop.Born;
        FTransform Transform(FQuat::Identity,FVector::ZeroVector,FVector::ZeroVector);
        if(Age>=0&&Age<.38f)
        {
            const FVector P=Drop.Origin+Drop.Velocity*Age-FVector(0,0,200*Age*Age);
            if(GetActorTransform().InverseTransformPosition(P).Z>.15f)
            {
                Active=true;const float Fade=1-Smooth(.20f,.38f,Age);
                Transform=FTransform((Drop.Velocity-FVector(0,0,400*Age)).ToOrientationQuat(),P,FVector(.014f,.007f,.007f)*Fade);
            }
        }
        Droplets->UpdateInstanceTransform(I,Transform,true,false,true);
    }
    Droplets->MarkRenderStateDirty();SetActorTickEnabled(Active);
}
void AGlistLaundryWater::ReactToFootstep(ACharacter* Character,bool bRunning,int32 Foot)
{
    for(TActorIterator<AGlistLaundryWater> It(Character->GetWorld());It;++It)
    {
        const FVector P=It->GetActorTransform().InverseTransformPosition(Character->GetActorLocation());
        if(FMath::Abs(P.X)>It->HalfExtent.X*1.5f||FMath::Abs(P.Y)>It->HalfExtent.Y*1.5f)continue;
        const FName Bone=Foot==1?TEXT("mixamorig_RightFoot"):TEXT("mixamorig_LeftFoot");
        FVector Sole=Character->GetMesh()->DoesSocketExist(Bone)?Character->GetMesh()->GetSocketLocation(Bone):Character->GetActorLocation();
        FHitResult Hit;FCollisionQueryParams Query(SCENE_QUERY_STAT(LaundryFootWater),false,Character);
        if(Character->GetWorld()->LineTraceSingleByChannel(Hit,Sole+FVector(0,0,25),Sole-FVector(0,0,130),ECC_Visibility,Query)&&Hit.ImpactNormal.Z>.9f)
            It->AddFootstep(Hit.ImpactPoint,bRunning);
    }
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Materials/Material.h"
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGlistLaundryWaterTest,"Glist.Water.FootContact",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FGlistLaundryWaterTest::RunTest(const FString&)
{
    auto* World=UWorld::CreateWorld(EWorldType::Game,false);
    auto* Water=World->SpawnActor<AGlistLaundryWater>(FVector(400,-800,0),FRotator::ZeroRotator);
    Water->DispatchBeginPlay();
    auto* Pool=Cast<UMaterialInstanceDynamic>(Water->Puddle->GetMaterial(0));
    TestTrue(TEXT("Single Layer Water is retained"),Pool&&Pool->GetMaterial()->GetShadingModels().HasShadingModel(MSM_SingleLayerWater));
    TestEqual(TEXT("Puddles do not block movement"),Water->Puddle->GetCollisionEnabled(),ECollisionEnabled::NoCollision);
    TestEqual(TEXT("Idle puddles have no allocated splash instances"),Water->Droplets->GetInstanceCount(),0);
    TestFalse(TEXT("An idle puddle does not tick"),Water->IsActorTickEnabled());
    TestTrue(TEXT("Puddle centre contains water"),Water->WetnessAt(Water->GetActorLocation())>.95f);
    TestEqual(TEXT("The rest of the room is dry"),Water->WetnessAt(Water->GetActorLocation()+FVector(400,0,0)),0.f);
    const FVector Samples[]={FVector(0,0,0),FVector(60,40,0),FVector(-100,0,0),FVector(0,90,0),FVector(25,10,4)};
    float Expected[UE_ARRAY_COUNT(Samples)];
    for(int32 I=0;I<UE_ARRAY_COUNT(Samples);++I)Expected[I]=Water->WetnessAt(Water->GetActorTransform().TransformPosition(Samples[I]));
    const FVector OldPosition=Water->GetActorLocation();
    Water->SetActorTransform(FTransform(FRotator(0,67,0),FVector(1400,600,0),FVector(1.7,.6,1)));
    Water->OnConstruction(Water->GetActorTransform());
    for(int32 I=0;I<UE_ARRAY_COUNT(Samples);++I)
        TestTrue(TEXT("Move, yaw and nonuniform scale preserve shape-space contacts"),FMath::IsNearlyEqual(Expected[I],Water->WetnessAt(Water->GetActorTransform().TransformPosition(Samples[I])),.0002f));
    TestEqual(TEXT("Moving removes water from its previous position"),Water->WetnessAt(OldPosition),0.f);
    if(Pool)
    {
        const auto X=Pool->K2_GetVectorParameterValue(TEXT("BasisX")),Y=Pool->K2_GetVectorParameterValue(TEXT("BasisY"));
        const FVector Delta=Water->GetActorTransform().TransformVector(FVector(Water->HalfExtent.X*.5,Water->HalfExtent.Y*.25,0));
        TestTrue(TEXT("The visible material uses the same transformed X coordinate"),FMath::IsNearlyEqual(float(FVector::DotProduct(Delta,FVector(X.R,X.G,X.B))),.5f,.0001f));
        TestTrue(TEXT("The visible material uses the same transformed Y coordinate"),FMath::IsNearlyEqual(float(FVector::DotProduct(Delta,FVector(Y.R,Y.G,Y.B))),.25f,.0001f));
    }
    FActorSpawnParameters DuplicateParams;DuplicateParams.Template=Water;
    auto* Copy=World->SpawnActor<AGlistLaundryWater>(FVector(-500,200,0),FRotator::ZeroRotator,DuplicateParams);
    Copy->OnConstruction(Copy->GetActorTransform());
    auto* CopyMaterial=Cast<UMaterialInstanceDynamic>(Copy->Puddle->GetMaterial(0));
    TestTrue(TEXT("Duplicated puddles own independent materials"),CopyMaterial&&CopyMaterial!=Pool&&CopyMaterial->GetOuter()==Copy);
    Water->ShapeSeed=29;Water->OnConstruction(Water->GetActorTransform());
    TestTrue(TEXT("Changing one shape does not change a duplicate"),CopyMaterial&&FMath::IsNearlyEqual(CopyMaterial->K2_GetScalarParameterValue(TEXT("Seed")),float(Copy->ShapeSeed)));
    const FVector Wet=Water->GetActorLocation();
    TestFalse(TEXT("Furniture above water does not splash"),Water->AddFootstep(Wet+FVector(0,0,45),true));
    TestFalse(TEXT("Dry floor does not splash"),Water->AddFootstep(Wet+FVector(400,0,0),true));
    TestTrue(TEXT("Walking sends a ripple to the moved puddle"),Water->AddFootstep(Wet,false));
    TestEqual(TEXT("Walking does not allocate droplets"),Water->Droplets->GetInstanceCount(),0);
    if(Pool){const auto Ripple=Pool->K2_GetVectorParameterValue(TEXT("Step0"));TestTrue(TEXT("Ripple position follows the actor"),FMath::IsNearlyEqual(Ripple.R,float(Wet.X),.01f)&&FMath::IsNearlyEqual(Ripple.G,float(Wet.Y),.01f));}
    TestTrue(TEXT("Running creates a splash"),Water->AddFootstep(Wet,true));
    Water->Tick(0);int32 Visible=0;FTransform T;
    for(int32 I=0;I<Water->Droplets->GetInstanceCount();++I){Water->Droplets->GetInstanceTransform(I,T,true);Visible+=!T.GetScale3D().IsNearlyZero();}
    TestEqual(TEXT("Six small droplets per running contact"),Visible,6);
    for(int32 I=0;I<100;++I)Water->AddFootstep(Wet,true);
    TestEqual(TEXT("Repeated contacts have a fixed instance budget"),Water->Droplets->GetInstanceCount(),48);
    World->DestroyWorld(false);return true;
}
#endif
