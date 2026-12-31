using NUnit.Framework;

namespace CloudQuest.Tests
{
    public class CloudSheetTests
    {
        private const float Ends = 1.5f, Middle = 1f;      // the stratus art, in world units

        [Test]
        public void HoldsAWholeNumberOfMiddles()
        {
            for (float wanted = 1f; wanted < 20f; wanted += 0.13f)
            {
                float middles = (CloudSheet.Length(wanted, Ends, Middle) - Ends) / Middle;
                Assert.That(middles, Is.EqualTo((int)(middles + 0.5f)).Within(1e-4f));
                Assert.That(middles, Is.GreaterThanOrEqualTo(1f));
            }
        }

        // deck widths of the spots in the levels, over the 0.95 of a stratus that can be stood on
        [TestCase(2.6f)] [TestCase(3f)] [TestCase(4f)] [TestCase(5f)] [TestCase(15f)]
        public void HardlyStretchesOnAnySpotInTheGame(float spot)
        {
            float wanted = spot / 0.95f;
            float stretch = wanted / CloudSheet.Length(wanted, Ends, Middle);
            Assert.That(stretch, Is.InRange(0.85f, 1.18f));
        }

        [Test]
        public void ArtWithNoRepeatingPartKeepsItsLength()
        {
            Assert.That(CloudSheet.Length(7f, 0f, 0f), Is.EqualTo(7f));
        }
    }
}
