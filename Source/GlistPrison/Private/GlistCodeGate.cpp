#include "GlistCodeGate.h"
#include "Components/StaticMeshComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameStateBase.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"
#include "GlistCodeGateTestProbe.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
AGlistCodeGate::AGlistCodeGate()
{
 PrimaryActorTick.bCanEverTick=true; bReplicates=true; bAlwaysRelevant=true; SetReplicateMovement(false);
 static ConstructorHelpers::FObjectFinder<UTexture2D> Artwork(TEXT("/Game/Prison/UI/T_KeypadPanelReference"));
 KeypadArtwork=Artwork.Object;
 static ConstructorHelpers::FObjectFinder<USoundBase> Tap(TEXT("/Game/Prison/Audio/S_KeypadSoftTap"));
 KeypressSound=Tap.Object;
 static ConstructorHelpers::FObjectFinder<USoundBase> Success(TEXT("/Game/Prison/Audio/S_KeypadSuccess"));
 SuccessSound=Success.Object;
 GateRoot=CreateDefaultSubobject<USceneComponent>(TEXT("GateRoot"));SetRootComponent(GateRoot);
 Frame=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Frame"));Frame->SetupAttachment(GateRoot);Frame->SetCollisionProfileName(TEXT("BlockAll"));
 Frame->SetMobility(EComponentMobility::Movable);
 LeftHinge=CreateDefaultSubobject<USceneComponent>(TEXT("LeftHinge"));LeftHinge->SetupAttachment(GateRoot);LeftHinge->SetRelativeLocation(FVector(0,-151.55,0));
 RightHinge=CreateDefaultSubobject<USceneComponent>(TEXT("RightHinge"));RightHinge->SetupAttachment(GateRoot);RightHinge->SetRelativeLocation(FVector(0,151.55,0));
 LeftLeaf=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("LeftLeaf"));LeftLeaf->SetupAttachment(LeftHinge);LeftLeaf->SetCollisionProfileName(TEXT("BlockAll"));
 RightLeaf=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("RightLeaf"));RightLeaf->SetupAttachment(RightHinge);RightLeaf->SetCollisionProfileName(TEXT("BlockAll"));
 for(USceneComponent* C:{GateRoot.Get(),LeftHinge.Get(),RightHinge.Get()})C->SetMobility(EComponentMobility::Movable);
 LeftLeaf->SetMobility(EComponentMobility::Movable);RightLeaf->SetMobility(EComponentMobility::Movable);
}
void AGlistCodeGate::BeginPlay()
{
 Super::BeginPlay();Apply(GetOpenFraction());SetActorTickEnabled(Motion.From!=Motion.To);
 if(FParse::Param(FCommandLine::Get(),TEXT("GlistGateTest"))||FParse::Param(FCommandLine::Get(),TEXT("GlistGateUXTest"))||FParse::Param(FCommandLine::Get(),TEXT("GlistGateNetTest"))||FParse::Param(FCommandLine::Get(),TEXT("GlistGateReview")))GetWorld()->SpawnActor<AGlistCodeGateTestProbe>();
}
double AGlistCodeGate::Clock() const {const auto* S=GetWorld()->GetGameState();return S?S->GetServerWorldTimeSeconds():GetWorld()->GetTimeSeconds();}
float AGlistCodeGate::GetOpenFraction() const
{
 float T=FMath::Clamp(float((Clock()-Motion.StartTime)/FMath::Max(.2f,MotionSeconds*FMath::Abs(Motion.To-Motion.From))),0.f,1.f);
 return FMath::Lerp(Motion.From,Motion.To,T*T*(3-2*T));
}
void AGlistCodeGate::Apply(float F){LeftHinge->SetRelativeRotation(FRotator(0,F*SwingDegrees,0));RightHinge->SetRelativeRotation(FRotator(0,-F*SwingDegrees,0));Applied=F;}
void AGlistCodeGate::OnRep_Motion(){SetActorTickEnabled(true);Apply(GetOpenFraction());}
void AGlistCodeGate::StartMotion(float Target)
{
 Motion.From=Applied;Motion.To=Target;Motion.StartTime=Clock();Motion.bOpen=Target>0;
 SetActorTickEnabled(true);ForceNetUpdate();
}
bool AGlistCodeGate::CanUse(const ACharacter* User,bool Aim) const
{
 if(!IsValid(Keypad)||!IsValid(User)||User->GetWorld()!=GetWorld())return false;
 FVector Eye;FRotator View;User->GetActorEyesViewPoint(Eye,View);
 const FVector Target=Keypad->GetActorLocation();const FVector D=Target-Eye;
 if(D.SizeSquared()>FMath::Square(220.f))return false;
 if(Aim&&FVector::DotProduct(View.Vector(),D.GetSafeNormal())<.88f)return false;
 FHitResult Hit;FCollisionQueryParams Params(SCENE_QUERY_STAT(CodeGateUse),true,User);
 return !GetWorld()->LineTraceSingleByChannel(Hit,Eye,Target,ECC_Visibility,Params)||Hit.GetActor()==Keypad;
}
bool AGlistCodeGate::Submit(ACharacter* User,const FString& Code)
{
 if(!HasAuthority()||!CanUse(User,false)||Code.Len()!=4)return false;
 for(TCHAR C:Code)if(C<'0'||C>'9')return false;
 double& Last=LastAttempts.FindOrAdd(User,-100.);
 if(Clock()-Last<.6)return false;Last=Clock();
 if(Code!=AccessCode)return false;
 GetWorldTimerManager().ClearTimer(RetryTimer);
 StartMotion(1);
 return true;
}
void AGlistCodeGate::RetryOpening(){StartMotion(1);}
float AGlistCodeGate::Clearance(float Fraction) const
{
 float Min=MAX_flt;
 for(int32 Side=0;Side<2;++Side)
 {
  const auto* Mesh=Side==0?LeftLeaf.Get():RightLeaf.Get();if(!Mesh->GetStaticMesh())continue;
  FTransform H(FRotator(0,(Side==0?1:-1)*SwingDegrees*Fraction,0),Side==0?LeftHinge->GetRelativeLocation():RightHinge->GetRelativeLocation());
  const FTransform T=Mesh->GetRelativeTransform()*H*GetActorTransform();const FBox B=Mesh->GetStaticMesh()->GetBoundingBox();const FVector S=T.GetScale3D().GetAbs();
  for(TActorIterator<ACharacter> It(GetWorld());It;++It)
  {
   const auto* C=It->GetCapsuleComponent();if(!C||C->GetCollisionEnabled()==ECollisionEnabled::NoCollision)continue;
   const FVector P=T.InverseTransformPosition(C->GetComponentLocation());const float HH=C->GetScaledCapsuleHalfHeight()/FMath::Max(.001f,S.Z);
   if(P.Z+HH<B.Min.Z||P.Z-HH>B.Max.Z)continue;
   float X=(P.X-FMath::Clamp(P.X,B.Min.X,B.Max.X))*S.X,Y=(P.Y-FMath::Clamp(P.Y,B.Min.Y,B.Max.Y))*S.Y;
   Min=FMath::Min(Min,FMath::Sqrt(X*X+Y*Y)-C->GetScaledCapsuleRadius()-2);
  }
 }
 return Min;
}
void AGlistCodeGate::Tick(float Dt)
{
 Super::Tick(Dt);float F=GetOpenFraction();
 if(HasAuthority()&&Clearance(F)<0&&!(Motion.bOpen&&Clearance(F)>Clearance(Applied)+.001f))
 {
  StartMotion(Applied);Motion.bOpen=true;ForceNetUpdate();SetActorTickEnabled(false);
  GetWorldTimerManager().SetTimer(RetryTimer,this,&AGlistCodeGate::RetryOpening,.5f,false);return;
 }
 Apply(F);if(FMath::IsNearlyEqual(F,Motion.To,.0001f))SetActorTickEnabled(false);
}
void AGlistCodeGate::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const{Super::GetLifetimeReplicatedProps(OutLifetimeProps);DOREPLIFETIME(AGlistCodeGate,Motion);}
