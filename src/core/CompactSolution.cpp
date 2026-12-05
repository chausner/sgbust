#include "core/CompactSolution.h"

#include <algorithm>
#include <bit>
#include <limits>
#include "core/BitStreamReader.h"
#include "core/BitStreamWriter.h"
#include "core/Grid.h"

namespace sgbust
{
	CompactSolution::CompactSolution()
	{}

	CompactSolution::CompactSolution(const CompactSolution& solution)
	{
		dataLength = solution.dataLength;
		if (solution.data != nullptr)
		{
			data = std::make_unique_for_overwrite<unsigned char[]>(dataLength);
			std::copy_n(solution.data.get(), dataLength, data.get());
		}
	}

	CompactSolution::CompactSolution(CompactSolution&& solution) noexcept
	{
		dataLength = solution.dataLength;
		data = std::move(solution.data);
		solution.dataLength = 0;
	}

	CompactSolution::CompactSolution(const Solution& solution, const Grid& grid, unsigned int minGroupSize)
	{
		Compact(solution, grid, minGroupSize);
	}

	CompactSolution::CompactSolution(std::unique_ptr<unsigned char[]> data, unsigned char dataLength)
	{
		this->data = std::move(data);
		this->dataLength = dataLength;
	}

	CompactSolution& CompactSolution::operator=(const CompactSolution& solution)
	{
		dataLength = solution.dataLength;
		if (solution.data != nullptr)
		{
			data = std::make_unique_for_overwrite<unsigned char[]>(dataLength);
			std::copy_n(solution.data.get(), dataLength, data.get());
		}
		else
			data = nullptr;

		return *this;
	}

	CompactSolution& CompactSolution::operator=(CompactSolution&& solution) noexcept
	{
		dataLength = solution.dataLength;
		data = std::move(solution.data);
		solution.dataLength = 0;

		return *this;
	}

	CompactSolution CompactSolution::Append(unsigned int step, unsigned int numGroups) const
	{
		BitStreamWriter bitStreamWriter({ data.get(), dataLength });
		bitStreamWriter.WriteBits(step, std::bit_width(numGroups - 1));
		auto [data, dataLength] = bitStreamWriter.GetDataAndSize();
		if (dataLength > std::numeric_limits<decltype(this->dataLength)>::max())
			throw std::runtime_error("Maximum solution length exceeded");

		return CompactSolution(std::move(data), dataLength);
	}

	Solution CompactSolution::Expand(const Grid& grid, unsigned int minGroupSize, unsigned int solutionLength) const
	{
		BitStreamReader bitStreamReader({ data.get(), dataLength });

		std::vector<unsigned char> steps;
		steps.reserve(solutionLength);

		Grid bg = grid;
		for (unsigned int i = 0; i < solutionLength; i++)
		{
			std::vector<Group> groups;
			bg.GetGroups(groups, minGroupSize);
			if (groups.empty())
				throw std::invalid_argument("Invalid solution");
			unsigned int step = bitStreamReader.ReadBits(std::bit_width(groups.size() - 1));
			if (step >= groups.size())
				throw std::invalid_argument("Invalid solution");
			bg.RemoveGroup(groups[step]);
			steps.push_back(step);
		}

		return Solution(steps);
	}

	void CompactSolution::Compact(const Solution& solution, const Grid& grid, unsigned int minGroupSize)
	{
		unsigned int length = solution.GetLength();

		BitStreamWriter bitStreamWriter;

		Grid bg = grid;
		for (unsigned int i = 0; i < length; i++)
		{
			unsigned char step = solution[i];
			std::vector<Group> groups;
			bg.GetGroups(groups, minGroupSize);
			if (step >= groups.size())
				throw std::invalid_argument("Invalid solution");
			bg.RemoveGroup(groups[step]);

			bitStreamWriter.WriteBits(step, std::bit_width(groups.size() - 1));
		}

		auto [data, dataLength] = bitStreamWriter.GetDataAndSize();
		if (dataLength > std::numeric_limits<decltype(this->dataLength)>::max())
			throw std::runtime_error("Maximum solution length exceeded");
		this->data = std::move(data);
		this->dataLength = dataLength;
	}
}