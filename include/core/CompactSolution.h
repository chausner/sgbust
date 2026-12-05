#pragma once

#include "Solution.h"
#include <memory>

namespace sgbust
{
	struct Grid;

#pragma pack(push, 1)
	struct CompactSolution
	{
		CompactSolution();
		CompactSolution(const CompactSolution& solution);
		CompactSolution(CompactSolution&& solution) noexcept;
		CompactSolution(const Solution& solution, const Grid& grid, unsigned int minGroupSize);
		CompactSolution& operator=(const CompactSolution& solution);
		CompactSolution& operator=(CompactSolution&& solution) noexcept;
		CompactSolution Append(unsigned int step, unsigned int numGroups) const;

		Solution Expand(const Grid& grid, unsigned int minGroupSize, unsigned int solutionLength) const;

	private:
		unsigned char dataLength = 0;
		std::unique_ptr<unsigned char[]> data;

		CompactSolution(std::unique_ptr<unsigned char[]> data, unsigned char dataLength);

		void Compact(const Solution& solution, const Grid& grid, unsigned int minGroupSize);
	};
#pragma pack(pop)
}