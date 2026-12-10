#include "GlistRoomDoor.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/CapsuleComponent.h"
#include "EngineUtils.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameStateBase.h"
#include "Net/UnrealNetwork.h"

AGlistRoomDoor::AGlistRoomDoor()
{
    PrimaryActorTick.bCanEverTick=true;
    bReplicates=true; bAlwaysRelevant=true; SetReplicateMovement(false);
    SetNetUpdateFrequency(20.f);
    DoorRoot=CreateDefaultSubobject<USceneComponent>(TEXT("DoorRoot"));SetRootComponent(DoorRoot);
    DoorRoot->SetMobility(EComponentMobility::Static);
    Frame=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Frame"));Frame->SetupAttachment(DoorRoot);
    Frame->SetMobility(EComponentMobility::Static);Frame->SetCollisionProfileName(TEXT("BlockAll"));
    Hinge=CreateDefaultSubobject<USceneComponent>(TEXT("Hinge"));Hinge->SetupAttachment(DoorRoot);
    Hinge->SetMobility(EComponentMobility::Movable);Hinge->SetRelativeLocation(FVector(0,43.5f,0));
    Leaf=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Leaf"));Leaf->SetupAttachment(Hinge);
    Leaf->SetMobility(EComponentMobility::Movable);Leaf->SetCollisionProfileName(TEXT("BlockAll"));
}
void AGlistRoomDoor::BeginPlay() { Super::BeginPlay();ApplyAngle(GetAngle()); }
double AGlistRoomDoor::ServerTime() const
{
    const auto* State=GetWorld()->GetGameState();
    return State?State->GetServerWorldTimeSeconds():GetWorld()->GetTimeSeconds();
}
float AGlistRoomDoor::GetAngle() const
{
    const float Distance=FMath::Abs(Motion.To-Motion.From);
    if(Distance<UE_SMALL_NUMBER)return Motion.To;
    float T=FMath::Clamp(float((ServerTime()-Motion.StartTime)/(FMath::Max(.2f,OpenDuration)*Distance/FMath::Max(30.f,SwingDegrees))),0.f,1.f);
    T=T*T*(3.f-2.f*T);
    return FMath::Lerp(Motion.From,Motion.To,T);
}
void AGlistRoomDoor::ApplyAngle(float Angle)
{
    Hinge->SetRelativeRotation(FRotator(0,Angle,0));AppliedAngle=Angle;
}
void AGlistRoomDoor::OnRep_Motion() { ApplyAngle(GetAngle()); }
FVector AGlistRoomDoor::GetInteractionLocation() const { return Leaf->Bounds.Origin; }
bool AGlistRoomDoor::CanInteract(const ACharacter* Character,const FRotator* ViewOverride) const
{
    if(!IsValid(Character)||Character->GetWorld()!=GetWorld())return false;
    FVector Eye;FRotator View;Character->GetActorEyesViewPoint(Eye,View);
    if(ViewOverride)View=ViewOverride->GetNormalized();
    if(FVector::DistSquared(Eye,GetInteractionLocation())>FMath::Square(InteractionRange+80.f))return false;
    FHitResult Hit;FCollisionQueryParams Params(SCENE_QUERY_STAT(RoomDoorInteraction),true,Character);
    if(GetWorld()->LineTraceSingleByChannel(Hit,Eye,Eye+View.Vector()*InteractionRange,ECC_Visibility,Params)&&Hit.GetActor()==this)return true;
    if(!Leaf->GetStaticMesh())return false;
    // Aiming through the little grille still targets the door, rather than
    // requiring the player to hit one narrow bar precisely.
    const FTransform T=Leaf->GetComponentTransform();
    const FVector Start=T.InverseTransformPosition(Eye);
    const FVector Delta=T.InverseTransformPosition(Eye+View.Vector()*InteractionRange)-Start;
    if(FMath::Abs(Delta.X)<UE_SMALL_NUMBER)return false;
    const float Fraction=-Start.X/Delta.X;
    if(Fraction<0||Fraction>1)return false;
    const FVector Point=Start+Delta*Fraction;
    const FBox Box=Leaf->GetStaticMesh()->GetBoundingBox();
    if(Point.Y<Box.Min.Y||Point.Y>Box.Max.Y||Point.Z<Box.Min.Z||Point.Z>Box.Max.Z)return false;
    const FVector PlanePoint=T.TransformPosition(Point);
    const bool Blocked=GetWorld()->LineTraceSingleByChannel(Hit,Eye,PlanePoint,ECC_Visibility,Params);
    return !Blocked||Hit.GetActor()==this;
}
void AGlistRoomDoor::StartMotion(float Goal,bool bOpen)
{
    Motion.From=AppliedAngle;Motion.To=Goal;Motion.StartTime=ServerTime();Motion.bOpen=bOpen;
    ForceNetUpdate();
}
bool AGlistRoomDoor::TryToggle(ACharacter* Character,const FRotator* ViewOverride)
{
    if(!HasAuthority()||!CanInteract(Character,ViewOverride)||ServerTime()-LastUseTime<.15)return false;
    LastUseTime=ServerTime();
    if(!Motion.bOpen)
    {
        // Swing away from the person operating the door on either side.
        const float Side=GetActorTransform().InverseTransformPosition(Character->GetActorLocation()).X;
        LastOpenAngle=Side>0?-SwingDegrees:SwingDegrees;
        StartMotion(LastOpenAngle,true);
    }
    else StartMotion(0,false);
    UE_LOG(LogTemp,Display,TEXT("GLIST_ROOM_DOOR_TOGGLE door=%s open=%d yaw=%.1f"),*GetName(),Motion.bOpen,Motion.To);
    return true;
}
bool AGlistRoomDoor::WouldHitPawn(float Angle) const
{
    return PawnClearance(Angle)<0;
}
float AGlistRoomDoor::PawnClearance(float Angle) const
{
    if(!Leaf->GetStaticMesh())return MAX_flt;
    FTransform Local(FRotator(0,Angle,0),Hinge->GetRelativeLocation(),Hinge->GetRelativeScale3D());
    const FTransform World=Local*GetActorTransform();
    const FBox Box=Leaf->GetStaticMesh()->GetBoundingBox();
    const FVector Scale=World.GetScale3D().GetAbs().ComponentMax(FVector(.001));
    float Clearance=MAX_flt;
    // Test character capsules against the candidate leaf in its own space. This
    // also works for newly spawned/networked pawns before physics proxies update.
    for(TActorIterator<ACharacter> It(GetWorld());It;++It)
    {
        const auto* Capsule=It->GetCapsuleComponent();
        if(!Capsule||Capsule->GetCollisionEnabled()==ECollisionEnabled::NoCollision)continue;
        const FVector P=World.InverseTransformPosition(Capsule->GetComponentLocation());
        const float Height=Capsule->GetScaledCapsuleHalfHeight()/Scale.Z;
        if(P.Z+Height<Box.Min.Z||P.Z-Height>Box.Max.Z)continue;
        const float Dx=(P.X-FMath::Clamp(P.X,Box.Min.X,Box.Max.X))*Scale.X;
        const float Dy=(P.Y-FMath::Clamp(P.Y,Box.Min.Y,Box.Max.Y))*Scale.Y;
        Clearance=FMath::Min(Clearance,FMath::Sqrt(Dx*Dx+Dy*Dy)-Capsule->GetScaledCapsuleRadius()-1.f);
    }
    return Clearance;
}
void AGlistRoomDoor::Tick(float Dt)
{
    Super::Tick(Dt);
    const float Next=GetAngle();
    if(FMath::Abs(Next-AppliedAngle)<.0001f)return;
    const float Clearance=HasAuthority()?PawnClearance(Next):MAX_flt;
    const bool bEscapingOverlap=Motion.bOpen&&Clearance>PawnClearance(AppliedAngle)+.001f;
    if(HasAuthority()&&FMath::Abs(Next-AppliedAngle)>.01f&&Clearance<0&&!bEscapingOverlap)
    {
        if(!Motion.bOpen)StartMotion(LastOpenAngle,true);
        else StartMotion(AppliedAngle,true);
        return;
    }
    ApplyAngle(Next);
}
void AGlistRoomDoor::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);DOREPLIFETIME(AGlistRoomDoor,Motion);
}
