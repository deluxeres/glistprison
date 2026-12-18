#include "DayNightCycleManager.h"
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FDayNightScheduleTest,"Glist.DayNight.ScheduleAndContinuity",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FDayNightScheduleTest::RunTest(const FString&)
{
    FDayNightConfiguration C;
    auto At=[&](double T){return ADayNightCycleManager::EvaluateTime(T,C);};
    TestTrue(TEXT("Day one authored morning"),At(0).Day==1&&At(0).Phase==EDayNightPhase::Morning&&At(0).NightWeight==0.f);
    TestTrue(TEXT("Day starts at one minute"),At(60).Phase==EDayNightPhase::Day);
    TestTrue(TEXT("Evening starts at 15 minutes"),At(900).Phase==EDayNightPhase::Evening);
    TestTrue(TEXT("Night starts at 17 minutes"),At(1020).Phase==EDayNightPhase::Night&&At(1020).NightWeight==1.f);
    TestTrue(TEXT("Dawn is morning at 19 minutes"),At(1140).Phase==EDayNightPhase::Morning);
    TestTrue(TEXT("Rollover at 1200 seconds"),At(1200).Day==2&&At(1200).CycleSeconds==0.&&At(1200).NightWeight==0.f);
    TestTrue(TEXT("Days are unbounded in gameplay"),At(1200.*1000000+30.).Day==1000001);
    TestTrue(TEXT("Dusk midpoint"),FMath::IsNearlyEqual(At(960).NightWeight,.5f));
    TestTrue(TEXT("Dawn midpoint"),FMath::IsNearlyEqual(At(1170).NightWeight,.5f));
    for(double T:{900.,1020.,1140.,1200.})TestTrue(FString::Printf(TEXT("Continuous lighting at %.0f"),T),FMath::Abs(At(T-.001).NightWeight-At(T+.001).NightWeight)<.00001f);
    float Last=0.f;for(double T=900;T<=1020;T+=.5){const float W=At(T).NightWeight;TestTrue(TEXT("Monotone dusk"),W>=Last);Last=W;}
    C.DayDurationSeconds=2400.;TestTrue(TEXT("Schedule scales with configured duration"),At(120).Phase==EDayNightPhase::Day&&At(2400).Day==2);
    C.MorningMinutes=2.f;const auto B=ADayNightCycleManager::PhaseBoundaries(C);TestTrue(TEXT("Phase weights editable"),FMath::IsNearlyEqual(B[0],2400.*2./21.,.001));
    return true;
}
#endif
