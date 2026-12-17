using NUnit.Framework;

namespace CloudQuest.Tests
{
    public class WaterCycleTests
    {
        [Test] public void Level3_1_StartsEmpty() { var c = new WaterCycleChecklist(WaterCycleStage.Evaporation, WaterCycleStage.Condensation); Assert.IsFalse(c.IsTicked(WaterCycleStage.Evaporation)); Assert.IsFalse(c.LevelDone); }
        [Test] public void Level3_2_StartsWithFirstTwoTicked() { var c = new WaterCycleChecklist(WaterCycleStage.Precipitation, WaterCycleStage.Collection); Assert.IsTrue(c.IsTicked(WaterCycleStage.Condensation)); Assert.IsFalse(c.IsTicked(WaterCycleStage.Precipitation)); }
        [Test] public void Tick_OutOfOrder_IsRefused() { var c = new WaterCycleChecklist(WaterCycleStage.Evaporation, WaterCycleStage.Condensation); Assert.IsFalse(c.Tick(WaterCycleStage.Condensation)); Assert.IsFalse(c.IsTicked(WaterCycleStage.Condensation)); }
        [Test] public void Tick_InOrder_FinishesLevel() { var c = new WaterCycleChecklist(WaterCycleStage.Evaporation, WaterCycleStage.Condensation); Assert.IsTrue(c.Tick(WaterCycleStage.Evaporation)); Assert.IsTrue(c.Tick(WaterCycleStage.Condensation)); Assert.IsTrue(c.LevelDone); }
        [Test] public void Tick_Twice_SecondReturnsFalse() { var c = new WaterCycleChecklist(WaterCycleStage.Evaporation, WaterCycleStage.Collection); c.Tick(WaterCycleStage.Evaporation); Assert.IsFalse(c.Tick(WaterCycleStage.Evaporation)); }
        [Test] public void Label_IsNumberedName() => Assert.AreEqual("4. Collection", WaterCycleChecklist.Label(WaterCycleStage.Collection));
    }
}
