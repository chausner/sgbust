#include "core/BitStreamWriter.h"

#include <ranges>

namespace sgbust
{
	BitStreamWriter::BitStreamWriter() : 
		bitsInLastByte(0)
	{}

	BitStreamWriter::BitStreamWriter(std::span<const unsigned char> data) : 
		buffer(data.data(), data.data() + data.size())
	{
		if (!data.empty())
		{
			bitsInLastByte = buffer.back();
			buffer.resize(buffer.size() - 1);
		}
		else
		{
			bitsInLastByte = 0;
		}
	}

	void BitStreamWriter::WriteBits(unsigned int symbol, unsigned int numBits)
	{
		if (bitsInLastByte > 0 && 8 - bitsInLastByte >= numBits)
		{
			buffer.back() |= static_cast<unsigned char>(symbol << bitsInLastByte);
		}
		else
		{
			int additionalBytesNeeded = (numBits - (bitsInLastByte > 0 ? (8 - bitsInLastByte) : 0) + 7) / 8;
			size_t originalBufferSize = buffer.size();
			buffer.resize(buffer.size() + sizeof(unsigned int));

			if (bitsInLastByte == 0)
				*reinterpret_cast<unsigned int*>(&buffer[originalBufferSize]) = symbol;
			else
				*reinterpret_cast<unsigned int*>(&buffer[originalBufferSize - 1]) |= symbol << bitsInLastByte;
			buffer.resize(originalBufferSize + additionalBytesNeeded);
		}

		bitsInLastByte = (bitsInLastByte + numBits) % 8;
	}

	std::tuple<std::unique_ptr<unsigned char[]>, size_t> BitStreamWriter::GetDataAndSize() const
	{
		auto data = std::make_unique_for_overwrite<unsigned char[]>(buffer.size() + 1);
		std::ranges::copy(buffer, data.get());
		data[buffer.size()] = bitsInLastByte;
		return std::make_tuple(std::move(data), buffer.size() + 1);
	}
}